"""Aperçus en lecture seule des originaux. Aucune extraction n'est enregistrée ici :
c'est un simple affichage, recalculé à chaque demande (l'extraction arrive en phase 2)."""

from __future__ import annotations

import html
from pathlib import Path

import mammoth
import nh3

from app.models import Document
from app.schemas.documents import DocumentText
from app.services.formats import KIND_BY_MIME, TEXT_KINDS, FileKind, decode_text

# Balises conservées dans un aperçu HTML ; tout script, formulaire ou cadre est retiré.
ALLOWED_TAGS = {
    "a", "abbr", "b", "blockquote", "br", "caption", "code", "col", "colgroup", "dd", "del",
    "div", "dl", "dt", "em", "figcaption", "figure", "h1", "h2", "h3", "h4", "h5", "h6", "hr",
    "i", "img", "ins", "kbd", "li", "mark", "ol", "p", "pre", "s", "samp", "small", "span",
    "strong", "sub", "sup", "table", "tbody", "td", "tfoot", "th", "thead", "tr", "u", "ul",
    "math", "mi", "mn", "mo", "ms", "mrow", "msub", "msup", "msubsup", "mfrac", "msqrt",
    "mroot", "mtext", "mtable", "mtr", "mtd", "semantics", "annotation",
}  # fmt: skip
ALLOWED_ATTRIBUTES = {
    "*": {"title", "lang", "dir"},
    "a": {"href"},
    "img": {"src", "alt", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan", "scope"},
    "annotation": {"encoding"},
    "code": {"class"},
}

PAGE_STYLE = """
body { font: 16px/1.6 system-ui, sans-serif; color: #1b2433; background: #fdfdfc;
       max-width: 52rem; margin: 0 auto; padding: 2rem 1.5rem; }
img { max-width: 100%; height: auto; }
table { border-collapse: collapse; margin: 1rem 0; }
td, th { border: 1px solid #c9d1de; padding: .35rem .6rem; vertical-align: top; }
pre, code { font-family: ui-monospace, monospace; background: #eef1f6; border-radius: 4px; }
pre { padding: .75rem; overflow-x: auto; }
.notice { font-size: .85rem; color: #5b6578; border-bottom: 1px solid #dde2ea;
          padding-bottom: .75rem; margin-bottom: 1.5rem; }
"""


class PreviewUnavailable(Exception):
    pass


def document_kind(doc: Document) -> FileKind:
    return KIND_BY_MIME[doc.source_file.mime_type]


def read_text(doc: Document, path: Path) -> DocumentText:
    kind = document_kind(doc)
    if kind not in TEXT_KINDS:
        raise PreviewUnavailable("Ce format n'est pas un fichier texte.")
    raw = path.read_bytes()
    encoding = doc.source_file.text_encoding
    if encoding:
        content = raw.decode(encoding, errors="replace")
        if content.startswith("﻿"):
            content = content[1:]
    else:
        content, encoding = decode_text(raw)
    return DocumentText(format=kind, encoding=encoding, content=content)


def sanitize(markup: str) -> str:
    return nh3.clean(
        markup,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto", "data"},
        link_rel="noopener noreferrer nofollow",
    )


def html_preview(doc: Document, path: Path) -> str:
    """Page HTML nettoyée pour un DOCX (converti par mammoth) ou un HTML importé."""
    kind = document_kind(doc)
    if kind is FileKind.DOCX:
        with path.open("rb") as handle:
            body = mammoth.convert_to_html(handle).value
        notice = "Aperçu simplifié du document Word : la mise en page exacte peut différer."
    elif kind is FileKind.HTML:
        body = read_text(doc, path).content
        notice = "Aperçu nettoyé : scripts, formulaires et styles externes retirés."
    else:
        raise PreviewUnavailable("Aperçu HTML disponible pour les formats DOCX et HTML.")
    title = html.escape(doc.title)
    return (
        '<!doctype html><html lang="fr"><head><meta charset="utf-8">'
        f"<title>{title}</title><style>{PAGE_STYLE}</style></head><body>"
        f'<p class="notice">{html.escape(notice)}</p>{sanitize(body)}</body></html>'
    )
