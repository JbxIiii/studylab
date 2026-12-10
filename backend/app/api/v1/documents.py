"""Bibliothèque : liste, fiche, modification, archivage, original et aperçus."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session

from app.api.errors import AppError
from app.core.config import get_settings
from app.db.session import get_session
from app.models import Document
from app.models.enums import DocumentStatus, DocumentType, SourceAuthority
from app.schemas.documents import (
    DashboardStats,
    DocumentDetail,
    DocumentPage,
    DocumentText,
    DocumentUpdate,
)
from app.services import documents as service
from app.services import previews
from app.services.formats import TEXT_KINDS, FileKind
from app.storage.originals import OriginalStore

router = APIRouter(tags=["bibliothèque"])
SessionDep = Annotated[Session, Depends(get_session)]

# Contenu importé affiché sur la même origine que l'application : aucun script ne
# doit pouvoir s'y exécuter. « sandbox » isole la page même si on l'ouvre directement.
SANDBOX_CSP = (
    "sandbox; default-src 'none'; img-src data: https:; style-src 'unsafe-inline'; font-src data:"
)
COMMON_HEADERS = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"}


def _document_or_404(session: Session, document_id: uuid.UUID) -> Document:
    doc = service.get_document(session, document_id)
    if doc is None:
        raise AppError(404, "document_not_found", "Document introuvable.")
    return doc


def _original_path(doc: Document) -> OriginalStore:
    store = OriginalStore(get_settings().originals_dir)
    if not store.exists(doc.source_file.storage_key):
        raise AppError(
            410,
            "original_missing",
            "Le fichier original est introuvable dans le stockage. Restaure une sauvegarde.",
        )
    return store


@router.get("/documents", response_model=DocumentPage)
def list_documents(
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=200)] = None,
    format: Annotated[list[FileKind] | None, Query()] = None,
    doc_type: DocumentType | None = None,
    authority: SourceAuthority | None = None,
    status: DocumentStatus | None = None,
    include_archived: bool = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: str | None = None,
) -> DocumentPage:
    try:
        return service.list_documents(
            session,
            q=q,
            formats=format,
            doc_type=doc_type,
            authority=authority,
            status=status,
            include_archived=include_archived,
            limit=limit,
            cursor=cursor,
        )
    except service.InvalidCursor as exc:
        raise AppError(422, "invalid_cursor", str(exc)) from exc


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: uuid.UUID, session: SessionDep) -> DocumentDetail:
    return service.to_detail(_document_or_404(session, document_id))


@router.patch("/documents/{document_id}", response_model=DocumentDetail)
def update_document(
    document_id: uuid.UUID, changes: DocumentUpdate, session: SessionDep
) -> DocumentDetail:
    doc = _document_or_404(session, document_id)
    return service.to_detail(service.update_document(session, doc, changes))


@router.post("/documents/{document_id}/archive", response_model=DocumentDetail)
def archive_document(document_id: uuid.UUID, session: SessionDep) -> DocumentDetail:
    doc = _document_or_404(session, document_id)
    return service.to_detail(service.set_archived(session, doc, archived=True))


@router.post("/documents/{document_id}/restore", response_model=DocumentDetail)
def restore_document(document_id: uuid.UUID, session: SessionDep) -> DocumentDetail:
    doc = _document_or_404(session, document_id)
    return service.to_detail(service.set_archived(session, doc, archived=False))


@router.get("/documents/{document_id}/original", response_class=FileResponse)
def download_original(
    document_id: uuid.UUID, session: SessionDep, download: bool = False
) -> FileResponse:
    """Le fichier original, octet pour octet, tel qu'il a été importé."""
    doc = _document_or_404(session, document_id)
    store = _original_path(doc)
    source = doc.source_file
    kind = previews.document_kind(doc)
    media_type = source.mime_type
    if kind in TEXT_KINDS and source.text_encoding:
        media_type = f"{media_type}; charset={source.text_encoding}"
    headers = dict(COMMON_HEADERS)
    # Le contenu d'une empreinte ne change jamais : le navigateur peut le garder.
    headers["Cache-Control"] = "private, max-age=31536000, immutable"
    if kind is not FileKind.PDF:
        headers["Content-Security-Policy"] = SANDBOX_CSP
    return FileResponse(
        store.path_for(source.storage_key),
        media_type=media_type,
        filename=doc.original_filename,
        content_disposition_type="attachment" if download else "inline",
        headers=headers,
    )


@router.get("/documents/{document_id}/text", response_model=DocumentText)
def document_text(document_id: uuid.UUID, session: SessionDep) -> DocumentText:
    """Contenu décodé d'un fichier texte (Markdown, TXT, HTML), pour l'aperçu."""
    doc = _document_or_404(session, document_id)
    store = _original_path(doc)
    try:
        return previews.read_text(doc, store.path_for(doc.source_file.storage_key))
    except previews.PreviewUnavailable as exc:
        raise AppError(409, "preview_unavailable", str(exc)) from exc


@router.get("/documents/{document_id}/preview", response_class=HTMLResponse)
def document_preview(document_id: uuid.UUID, session: SessionDep) -> HTMLResponse:
    """Aperçu HTML nettoyé d'un DOCX ou d'un HTML, sans aucun script."""
    doc = _document_or_404(session, document_id)
    store = _original_path(doc)
    try:
        page = previews.html_preview(doc, store.path_for(doc.source_file.storage_key))
    except previews.PreviewUnavailable as exc:
        raise AppError(409, "preview_unavailable", str(exc)) from exc
    return HTMLResponse(page, headers={**COMMON_HEADERS, "Content-Security-Policy": SANDBOX_CSP})


@router.get("/dashboard", response_model=DashboardStats, tags=["tableau de bord"])
def dashboard(session: SessionDep) -> DashboardStats:
    return service.dashboard(session)
