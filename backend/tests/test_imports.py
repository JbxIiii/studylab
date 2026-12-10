"""Import : formats, refus, doublons exacts, stockage immuable."""

from __future__ import annotations

import hashlib
import os
import stat
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests import samples

Upload = tuple[str, bytes]


def import_files(
    client: TestClient, files: list[Upload], paths: list[str] | None = None
) -> dict[str, Any]:
    batch = client.post("/api/v1/imports").json()
    response = client.post(
        f"/api/v1/imports/{batch['id']}/files",
        files=[("files", (name, data)) for name, data in files],
        data={"relative_paths": paths} if paths else None,
    )
    assert response.status_code == 200, response.text
    done = client.post(f"/api/v1/imports/{batch['id']}/complete")
    assert done.status_code == 200
    return done.json()


def outcomes(batch: dict[str, Any]) -> dict[str, str]:
    return {item["original_filename"]: item["outcome"] for item in batch["items"]}


def test_the_five_formats_are_accepted(client: TestClient) -> None:
    batch = import_files(
        client,
        [
            ("chap1.pdf", samples.pdf(pages=3)),
            ("td.docx", samples.docx(title="TD n°2")),
            ("resume.html", samples.html_page()),
            ("cours.md", samples.markdown()),
            ("notes.txt", samples.latin1_text()),
        ],
    )
    assert set(outcomes(batch).values()) == {"new"}
    assert batch["status"] == "completed"
    assert batch["counts"] == {"new": 5}

    docs = client.get("/api/v1/documents").json()
    by_name = {d["original_filename"]: d for d in docs["items"]}
    assert by_name["chap1.pdf"]["format"] == "pdf"
    assert by_name["chap1.pdf"]["page_count"] == 3
    assert by_name["td.docx"]["title"] == "TD n°2"
    assert by_name["resume.html"]["title"] == "Résumé RDM"
    assert by_name["cours.md"]["title"] == "Thermochimie — Cours détaillé"
    assert by_name["notes.txt"]["title"] == "notes"


def test_reimporting_the_same_files_stores_nothing_new(client: TestClient) -> None:
    files = [("a.pdf", samples.pdf("A")), ("b.md", samples.markdown())]
    import_files(client, files)
    originals = get_settings().originals_dir
    stored_before = sorted(p for p in originals.rglob("*") if p.is_file())

    # Même contenu, autres noms : toujours des doublons exacts.
    again = import_files(client, [("copie de a.pdf", files[0][1]), ("b.md", files[1][1])])
    assert set(outcomes(again).values()) == {"exact_duplicate"}
    assert all(item["document_id"] for item in again["items"])
    assert sorted(p for p in originals.rglob("*") if p.is_file()) == stored_before
    assert client.get("/api/v1/documents").json()["total"] == 2


def test_duplicate_inside_one_batch(client: TestClient) -> None:
    data = samples.pdf("même contenu")
    batch = import_files(client, [("un.pdf", data), ("deux.pdf", data)])
    assert outcomes(batch) == {"un.pdf": "new", "deux.pdf": "exact_duplicate"}


def test_original_is_stored_under_its_hash_and_read_only(client: TestClient) -> None:
    data = samples.pdf("immuable")
    import_files(client, [("immuable.pdf", data)])
    digest = hashlib.sha256(data).hexdigest()
    path = get_settings().originals_dir / digest[:2] / digest[2:4] / f"{digest}.pdf"
    assert path.read_bytes() == data
    assert not path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)


@pytest.mark.parametrize(
    ("name", "data", "expected"),
    [
        ("vide.pdf", b"", "Le fichier est vide."),
        ("faux.pdf", b"ceci n'est pas un PDF", "ne correspond pas au contenu"),
        ("ancien.doc", b"\xd0\xcf\x11\xe0" + b"\x00" * 600, "Ancien format Office"),
        ("photo.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "images"),
        ("programme.c", b"int main(void) { return 0; }", "Extension .c non prise en charge"),
        ("bombe.docx", samples.zip_bomb(), "Archive anormale"),
        ("pdf-deguise.txt", samples.pdf(), "ne correspond pas au contenu"),
    ],
)
def test_bad_files_are_rejected_with_a_clear_message(
    client: TestClient, name: str, data: bytes, expected: str
) -> None:
    batch = import_files(client, [(name, data)])
    item = batch["items"][0]
    assert item["outcome"] == "rejected"
    assert expected in item["message"]
    assert batch["status"] == "completed_with_errors"
    assert client.get("/api/v1/documents").json()["total"] == 0
    assert not list(get_settings().tmp_dir.iterdir())  # aucun fichier temporaire oublié


def test_too_large_file_is_rejected(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STUDYLAB_MAX_UPLOAD_MB", "1")
    get_settings.cache_clear()
    batch = import_files(client, [("gros.txt", b"a" * (1024 * 1024 + 10))])
    assert batch["items"][0]["outcome"] == "rejected"
    assert "trop volumineux" in batch["items"][0]["message"]


def test_one_bad_file_does_not_block_the_others(client: TestClient) -> None:
    batch = import_files(client, [("ok.md", samples.markdown()), ("vide.txt", b"")])
    assert outcomes(batch) == {"ok.md": "new", "vide.txt": "rejected"}


def test_encrypted_pdf_is_kept_with_a_warning(client: TestClient) -> None:
    batch = import_files(client, [("protege.pdf", samples.encrypted_pdf())])
    item = batch["items"][0]
    assert item["outcome"] == "new"
    assert "mot de passe" in item["message"]


def test_folder_import_keeps_relative_paths_safely(client: TestClient) -> None:
    batch = import_files(
        client,
        [("Chapitre 1.pdf", samples.pdf("thermo")), ("evil.md", samples.markdown())],
        paths=["S2/THERMOCHIMIE/Chapitre 1.pdf", "../../etc/evil.md"],
    )
    docs = {d["original_filename"]: d for d in client.get("/api/v1/documents").json()["items"]}
    assert set(outcomes(batch).values()) == {"new"}
    assert docs["Chapitre 1.pdf"]["origin"] == "project_folder"
    assert docs["Chapitre 1.pdf"]["origin_ref"] == "S2/THERMOCHIMIE/Chapitre 1.pdf"
    assert docs["evil.md"]["origin_ref"] == "etc/evil.md"


def test_filename_with_path_is_reduced_to_its_name(client: TestClient) -> None:
    batch = import_files(client, [("..\\..\\Windows\\cours.md", samples.markdown())])
    assert batch["items"][0]["original_filename"] == "cours.md"


def test_paths_must_match_files(client: TestClient) -> None:
    batch = client.post("/api/v1/imports").json()
    response = client.post(
        f"/api/v1/imports/{batch['id']}/files",
        files=[("files", ("a.md", samples.markdown())), ("files", ("b.md", b"# B"))],
        data={"relative_paths": ["seulement-un.md"]},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "relative_paths_mismatch"


def test_closed_batch_refuses_new_files(client: TestClient) -> None:
    batch = client.post("/api/v1/imports").json()
    client.post(f"/api/v1/imports/{batch['id']}/complete")
    response = client.post(
        f"/api/v1/imports/{batch['id']}/files", files=[("files", ("a.md", b"# A"))]
    )
    assert response.status_code == 409
    assert response.json()["code"] == "import_batch_closed"


def test_import_is_written_to_the_audit_log(client: TestClient) -> None:
    from sqlalchemy import select

    from app.db.session import get_sessionmaker
    from app.models import AuditLog

    import_files(client, [("a.md", samples.markdown())])
    with get_sessionmaker()() as session:
        actions = session.scalars(select(AuditLog.action)).all()
    assert actions == ["imported"]


@pytest.mark.skipif(os.name == "nt", reason="droits POSIX")
def test_temporary_files_are_cleaned(client: TestClient) -> None:
    import_files(client, [("a.pdf", samples.pdf()), ("vide.pdf", b"")])
    assert not list(get_settings().tmp_dir.iterdir())
