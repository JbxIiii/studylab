"""Fabrique de petits fichiers réels (PDF, DOCX, HTML, Markdown, texte) pour les tests."""

from __future__ import annotations

import io
import zipfile

import pymupdf


def pdf(text: str = "Chapitre 1 : le premier principe", pages: int = 1) -> bytes:
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page()
        page.insert_text((72, 72), f"{text} — page {index + 1}")
    data = document.tobytes()
    document.close()
    return bytes(data)


def encrypted_pdf() -> bytes:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Secret")
    data = document.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="proprio", user_pw="lecture"
    )
    document.close()
    return bytes(data)


DOCX_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>"""
DOCX_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def docx(paragraph: str = "Exercice 1 — Calculer l'intégrale.", title: str | None = None) -> bytes:
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{paragraph}</w:t></w:r></w:p></w:body></w:document>"
    )
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/'
        'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f"<dc:title>{title or ''}</dc:title></cp:coreProperties>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES)
        archive.writestr("_rels/.rels", DOCX_RELS)
        archive.writestr("word/document.xml", document)
        archive.writestr("docProps/core.xml", core)
    return buffer.getvalue()


def zip_bomb() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES)
        archive.writestr("word/document.xml", "0" * (50 * 1024 * 1024))
    return buffer.getvalue()


def markdown() -> bytes:
    return (
        "# Thermochimie — Cours détaillé\n\n"
        "## 1. Premier principe\n\n"
        "```latex\n\\Delta U = W + Q\n```\n\n"
        "| Grandeur | Unité |\n|---|---|\n| W | J |\n"
    ).encode()


def html_page() -> bytes:
    return (
        "<!doctype html><html><head><title>Résumé RDM</title>"
        "<script>alert('pirate')</script></head><body><h1>Statique</h1>"
        '<p onclick="alert(1)">Somme des forces nulle.</p>'
        "<iframe src='https://exemple.com'></iframe></body></html>"
    ).encode()


def latin1_text() -> bytes:
    return "Énoncé : déterminer la résistance équivalente. Réponse : 12 ohms. Vérifier les unités, puis conclure sur la cohérence du résultat obtenu.".encode(
        "cp1252"
    )
