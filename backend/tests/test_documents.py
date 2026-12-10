"""Bibliothèque : liste, filtres, fiche, modification, archivage, original, aperçus."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests import samples
from tests.test_imports import import_files


def _ids(client: TestClient) -> dict[str, str]:
    items = client.get("/api/v1/documents", params={"include_archived": True}).json()["items"]
    return {d["original_filename"]: d["id"] for d in items}


def test_list_search_filters_and_pagination(client: TestClient) -> None:
    import_files(
        client,
        [(f"chapitre-{i}.pdf", samples.pdf(f"chapitre {i}")) for i in range(5)]
        + [("thermo.md", samples.markdown())],
        paths=[f"S2/RDM/chapitre-{i}.pdf" for i in range(5)] + ["S2/THERMOCHIMIE/thermo.md"],
    )
    assert client.get("/api/v1/documents", params={"q": "thermo"}).json()["total"] == 1
    assert client.get("/api/v1/documents", params={"q": "rdm"}).json()["total"] == 5
    assert client.get("/api/v1/documents", params={"format": "markdown"}).json()["total"] == 1

    first = client.get("/api/v1/documents", params={"limit": 4}).json()
    assert first["total"] == 6 and len(first["items"]) == 4 and first["next_cursor"]
    second = client.get(
        "/api/v1/documents", params={"limit": 4, "cursor": first["next_cursor"]}
    ).json()
    assert len(second["items"]) == 2 and second["next_cursor"] is None
    seen = [d["id"] for d in first["items"] + second["items"]]
    assert len(set(seen)) == 6


def test_invalid_cursor_is_a_clean_error(client: TestClient) -> None:
    response = client.get("/api/v1/documents", params={"cursor": "n'importe-quoi"})
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_cursor"


def test_detail_update_and_audit(client: TestClient) -> None:
    import_files(client, [("td.pdf", samples.pdf())])
    doc_id = _ids(client)["td.pdf"]
    detail = client.get(f"/api/v1/documents/{doc_id}").json()
    assert detail["source_file"]["sha256"]
    assert detail["doc_type"] == "other" and detail["authority"] == "unknown"

    response = client.patch(
        f"/api/v1/documents/{doc_id}",
        json={
            "title": "  TD 4 — Chimie organique ",
            "doc_type": "exercises",
            "authority": "official",
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "TD 4 — Chimie organique"
    assert updated["doc_type"] == "exercises" and updated["authority"] == "official"

    bad = client.patch(f"/api/v1/documents/{doc_id}", json={"doc_type": "roman"})
    assert bad.status_code == 422
    assert bad.headers["content-type"].startswith("application/problem+json")


def test_archive_hides_without_deleting(client: TestClient) -> None:
    data = samples.pdf("à archiver")
    import_files(client, [("vieux.pdf", data)])
    doc_id = _ids(client)["vieux.pdf"]
    assert client.post(f"/api/v1/documents/{doc_id}/archive").json()["status"] == "archived"
    assert client.get("/api/v1/documents").json()["total"] == 0
    assert client.get(f"/api/v1/documents/{doc_id}/original").content == data

    # Réimporter le même fichier pointe vers le document archivé, sans doublon.
    again = import_files(client, [("vieux.pdf", data)])
    assert again["items"][0]["outcome"] == "exact_duplicate"
    assert again["items"][0]["document_id"] == doc_id

    assert client.post(f"/api/v1/documents/{doc_id}/restore").json()["status"] == "imported"
    assert client.get("/api/v1/documents").json()["total"] == 1


def test_original_is_served_byte_for_byte(client: TestClient) -> None:
    data = samples.pdf("original")
    import_files(client, [("Équations différentielles.pdf", data)])
    doc_id = _ids(client)["Équations différentielles.pdf"]
    response = client.get(f"/api/v1/documents/{doc_id}/original")
    assert response.content == data
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "inline" in response.headers["content-disposition"]
    assert "%C3%89quations" in response.headers["content-disposition"]
    download = client.get(f"/api/v1/documents/{doc_id}/original", params={"download": True})
    assert download.headers["content-disposition"].startswith("attachment")


def test_imported_html_can_never_run_scripts(client: TestClient) -> None:
    import_files(client, [("resume.html", samples.html_page())])
    doc_id = _ids(client)["resume.html"]

    original = client.get(f"/api/v1/documents/{doc_id}/original")
    assert original.headers["content-security-policy"].startswith("sandbox")

    preview = client.get(f"/api/v1/documents/{doc_id}/preview")
    assert preview.status_code == 200
    assert preview.headers["content-security-policy"].startswith("sandbox")
    assert "<script" not in preview.text and "onclick" not in preview.text
    assert "<iframe" not in preview.text
    assert "Somme des forces nulle." in preview.text


def test_docx_preview(client: TestClient) -> None:
    import_files(client, [("td.docx", samples.docx("Calculer l'intégrale de x²."))])
    doc_id = _ids(client)["td.docx"]
    preview = client.get(f"/api/v1/documents/{doc_id}/preview")
    assert (
        "Calculer l&#39;intégrale de x²." in preview.text or "Calculer l'intégrale" in preview.text
    )


def test_text_preview_decodes_the_original_encoding(client: TestClient) -> None:
    import_files(client, [("notes.txt", samples.latin1_text()), ("cours.md", samples.markdown())])
    ids = _ids(client)
    text = client.get(f"/api/v1/documents/{ids['notes.txt']}/text").json()
    assert text["content"].startswith("Énoncé : déterminer")
    assert text["encoding"] != "utf-8"
    md = client.get(f"/api/v1/documents/{ids['cours.md']}/text").json()
    assert md["format"] == "markdown" and "\\Delta U = W + Q" in md["content"]


def test_previews_refuse_the_wrong_format(client: TestClient) -> None:
    import_files(client, [("chap.pdf", samples.pdf())])
    doc_id = _ids(client)["chap.pdf"]
    assert client.get(f"/api/v1/documents/{doc_id}/text").json()["code"] == "preview_unavailable"
    assert client.get(f"/api/v1/documents/{doc_id}/preview").status_code == 409


def test_missing_original_is_reported(client: TestClient) -> None:
    from app.core.config import get_settings

    import_files(client, [("perdu.md", samples.markdown())])
    doc_id = _ids(client)["perdu.md"]
    for path in get_settings().originals_dir.rglob("*.md"):
        path.chmod(0o644)
        path.unlink()
    response = client.get(f"/api/v1/documents/{doc_id}/original")
    assert response.status_code == 410
    assert response.json()["code"] == "original_missing"


def test_unknown_document_is_404(client: TestClient) -> None:
    response = client.get("/api/v1/documents/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert response.json()["code"] == "document_not_found"


def test_dashboard_counts(client: TestClient) -> None:
    import_files(
        client,
        [("a.pdf", samples.pdf("a")), ("b.pdf", samples.pdf("b")), ("c.md", samples.markdown())],
    )
    doc_id = _ids(client)["a.pdf"]
    client.post(f"/api/v1/documents/{doc_id}/archive")
    stats = client.get("/api/v1/dashboard").json()
    assert stats["documents_total"] == 2
    assert stats["documents_archived"] == 1
    assert stats["by_format"] == {"pdf": 1, "markdown": 1}
    assert stats["storage_files"] == 3
    assert stats["storage_bytes"] > 0
    assert stats["last_batches"][0]["counts"] == {"new": 3}
