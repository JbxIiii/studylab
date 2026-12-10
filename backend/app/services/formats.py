"""Identification du format réel d'un fichier, par son contenu et non par son extension.

Formats acceptés : PDF, DOCX, HTML, Markdown, texte. Tout le reste est refusé avec un
message clair. Ajouter un format = ajouter une branche ici, puis un extracteur (phase 2).
"""

from __future__ import annotations

import html
import re
import zipfile
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from charset_normalizer import from_bytes


class FileKind(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    HTML = "html"
    MARKDOWN = "markdown"
    TEXT = "text"


MIME_TYPES: dict[FileKind, str] = {
    FileKind.PDF: "application/pdf",
    FileKind.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    FileKind.HTML: "text/html",
    FileKind.MARKDOWN: "text/markdown",
    FileKind.TEXT: "text/plain",
}
KIND_BY_MIME = {mime: kind for kind, mime in MIME_TYPES.items()}

EXTENSIONS: dict[FileKind, set[str]] = {
    FileKind.PDF: {".pdf"},
    FileKind.DOCX: {".docx"},
    FileKind.HTML: {".html", ".htm", ".xhtml"},
    FileKind.MARKDOWN: {".md", ".markdown"},
    FileKind.TEXT: {".txt"},
}
CANONICAL_EXTENSION = {
    FileKind.PDF: "pdf",
    FileKind.DOCX: "docx",
    FileKind.HTML: "html",
    FileKind.MARKDOWN: "md",
    FileKind.TEXT: "txt",
}
TEXT_KINDS = {FileKind.HTML, FileKind.MARKDOWN, FileKind.TEXT}
ACCEPTED = "PDF, DOCX, HTML, Markdown (.md) et texte (.txt)"

# Garde-fous contre les archives piégées (un DOCX est une archive ZIP).
ZIP_MAX_ENTRIES = 5_000
ZIP_MAX_UNCOMPRESSED = 300 * 1024 * 1024
ZIP_MAX_RATIO = 200


class RejectedFile(Exception):
    """Fichier refusé à l'import : `code` stable, `message` en français pour l'interface."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class FormatInfo:
    kind: FileKind
    mime_type: str
    extension: str
    title: str | None = None
    page_count: int | None = None
    text_encoding: str | None = None
    notes: list[str] = field(default_factory=list)


def _extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def detect(path: Path, filename: str) -> FormatInfo:
    """Lit le fichier déjà écrit sur disque et renvoie son format, ou lève RejectedFile."""
    ext = _extension(filename)
    with path.open("rb") as handle:
        head = handle.read(4096)

    if not head:
        raise RejectedFile("empty_file", "Le fichier est vide.")

    if b"%PDF-" in head[:1024]:
        info = _inspect_pdf(path)
    elif head.startswith(b"PK\x03\x04"):
        info = _inspect_zip(path, ext)
    elif head.startswith(b"\xd0\xcf\x11\xe0"):
        raise RejectedFile(
            "legacy_office",
            "Ancien format Office (.doc, .xls, .ppt) : enregistre-le en .docx pour l'importer.",
        )
    elif _looks_like_known_binary(head):
        raise RejectedFile(
            "unsupported_format",
            "Les images et autres fichiers binaires ne sont pas encore pris en charge "
            f"({ACCEPTED}).",
        )
    else:
        info = _inspect_text(path, ext, head)

    if ext and ext not in EXTENSIONS[info.kind]:
        if ext in {e for exts in EXTENSIONS.values() for e in exts}:
            raise RejectedFile(
                "extension_mismatch",
                f"L'extension {ext} ne correspond pas au contenu, qui est un fichier "
                f"{info.kind.value.upper()}.",
            )
        info.notes.append(
            f"Extension {ext} inhabituelle : contenu reconnu comme {info.kind.value}."
        )
    return info


def _looks_like_known_binary(head: bytes) -> bool:
    signatures = (
        b"\x89PNG",
        b"\xff\xd8\xff",
        b"GIF8",
        b"RIFF",
        b"\x7fELF",
        b"MZ",
        b"Rar!",
        b"7z\xbc\xaf",
        b"\x1f\x8b",
    )
    return head.startswith(signatures)


def _inspect_pdf(path: Path) -> FormatInfo:
    import pymupdf

    info = FormatInfo(FileKind.PDF, MIME_TYPES[FileKind.PDF], CANONICAL_EXTENSION[FileKind.PDF])
    try:
        with pymupdf.open(path, filetype="pdf") as document:
            if document.needs_pass:
                info.notes.append(
                    "PDF protégé par un mot de passe : il est conservé, mais son texte ne pourra "
                    "pas être extrait."
                )
            else:
                info.page_count = document.page_count
    except Exception as exc:
        raise RejectedFile("corrupted_pdf", "Ce PDF est endommagé et ne peut pas être lu.") from exc
    return info


def _inspect_zip(path: Path, ext: str) -> FormatInfo:
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            total = sum(entry.file_size for entry in entries)
            compressed = sum(entry.compress_size for entry in entries) or 1
            if (
                len(entries) > ZIP_MAX_ENTRIES
                or total > ZIP_MAX_UNCOMPRESSED
                or total / compressed > ZIP_MAX_RATIO
            ):
                raise RejectedFile(
                    "suspicious_archive",
                    "Archive anormale (taille décompressée excessive) : "
                    "fichier refusé par sécurité.",
                )
            names = {entry.filename for entry in entries}
            if "[Content_Types].xml" in names and "word/document.xml" in names:
                info = FormatInfo(
                    FileKind.DOCX, MIME_TYPES[FileKind.DOCX], CANONICAL_EXTENSION[FileKind.DOCX]
                )
                if "docProps/core.xml" in names:
                    info.title = _docx_title(archive.read("docProps/core.xml"))
                return info
    except zipfile.BadZipFile as exc:
        raise RejectedFile("corrupted_archive", "Ce fichier est endommagé.") from exc
    if ext == ".docx":
        raise RejectedFile("invalid_docx", "Ce fichier .docx n'est pas un document Word valide.")
    raise RejectedFile(
        "unsupported_format",
        "Les archives et documents Office autres que Word ne sont pas pris en charge "
        f"({ACCEPTED}).",
    )


def _docx_title(core_xml: bytes) -> str | None:
    match = re.search(rb"<dc:title>(.*?)</dc:title>", core_xml, re.DOTALL)
    if not match:
        return None
    return _clean_title(html.unescape(match.group(1).decode("utf-8", errors="replace")))


def _inspect_text(path: Path, ext: str, head: bytes) -> FormatInfo:
    if b"\x00" in head:
        raise RejectedFile(
            "unsupported_format", f"Fichier binaire non reconnu ({ACCEPTED} uniquement)."
        )
    if ext in EXTENSIONS[FileKind.PDF] | EXTENSIONS[FileKind.DOCX]:
        raise RejectedFile(
            "extension_mismatch",
            f"L'extension {ext} ne correspond pas au contenu : ce n'est pas un vrai fichier "
            f"{ext[1:].upper()}.",
        )
    raw = path.read_bytes()
    text, encoding = decode_text(raw)

    # Une extension de texte connue décide ; le contenu ne sert que pour les autres.
    if ext in EXTENSIONS[FileKind.MARKDOWN]:
        kind = FileKind.MARKDOWN
    elif ext in EXTENSIONS[FileKind.HTML]:
        kind = FileKind.HTML
    elif ext in EXTENSIONS[FileKind.TEXT]:
        kind = FileKind.TEXT
    elif re.match(r"\s*(<!doctype html|<html)", text, re.I):
        kind = FileKind.HTML
    else:
        raise RejectedFile(
            "unsupported_format",
            f"Extension {ext or '(aucune)'} non prise en charge ({ACCEPTED}).",
        )

    info = FormatInfo(kind, MIME_TYPES[kind], CANONICAL_EXTENSION[kind], text_encoding=encoding)
    if encoding != "utf-8":
        info.notes.append(f"Encodage détecté : {encoding}.")
    if kind is FileKind.MARKDOWN:
        heading = re.search(r"^#\s+(.+?)\s*#*\s*$", text, re.MULTILINE)
        info.title = _clean_title(heading.group(1)) if heading else None
    elif kind is FileKind.HTML:
        found = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
        info.title = _clean_title(html.unescape(found.group(1))) if found else None
    return info


def decode_text(raw: bytes) -> tuple[str, str]:
    """Décode un texte : UTF-8 d'abord, sinon l'encodage le plus probable."""
    try:
        return raw.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        pass
    best = from_bytes(raw).best()
    if best is None or best.encoding is None:
        raise RejectedFile("unknown_encoding", "Encodage du texte impossible à déterminer.")
    return str(best), best.encoding


def _clean_title(value: str) -> str | None:
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"^Microsoft Word\s*-\s*", "", value)
    return value[:300] or None


def title_from_filename(filename: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(r"[_]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" .-")
    return (stem or filename)[:300]
