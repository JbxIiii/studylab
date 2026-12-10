"""Consultation et modification des documents de la bibliothèque."""

from __future__ import annotations

import base64
import binascii
import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Document, ImportBatch, SourceFile
from app.models.enums import DocumentStatus, DocumentType, SourceAuthority
from app.schemas.documents import (
    DashboardStats,
    DocumentDetail,
    DocumentPage,
    DocumentSummary,
    DocumentUpdate,
    ImportBatchOut,
    SourceFileOut,
)
from app.services import audit
from app.services.formats import KIND_BY_MIME, MIME_TYPES, FileKind


class InvalidCursor(Exception):
    pass


def _summary_fields(doc: Document) -> dict[str, Any]:
    return {
        "id": doc.id,
        "title": doc.title,
        "original_filename": doc.original_filename,
        "format": KIND_BY_MIME[doc.source_file.mime_type],
        "doc_type": doc.doc_type,
        "authority": doc.authority,
        "status": doc.status,
        "origin": doc.origin,
        "origin_ref": doc.origin_ref,
        "size_bytes": doc.source_file.size_bytes,
        "page_count": doc.source_file.page_count,
        "imported_at": doc.imported_at,
    }


def to_summary(doc: Document) -> DocumentSummary:
    return DocumentSummary(**_summary_fields(doc))


def to_detail(doc: Document) -> DocumentDetail:
    return DocumentDetail(
        **_summary_fields(doc),
        notes=doc.notes,
        updated_at=doc.updated_at,
        source_file=SourceFileOut.model_validate(doc.source_file),
    )


def _encode_cursor(doc: Document) -> str:
    raw = json.dumps({"t": doc.imported_at.isoformat(), "id": str(doc.id)})
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        data = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return datetime.fromisoformat(data["t"]), uuid.UUID(data["id"])
    except (ValueError, KeyError, TypeError, binascii.Error) as exc:
        raise InvalidCursor("Curseur de pagination invalide.") from exc


def list_documents(
    session: Session,
    *,
    q: str | None = None,
    formats: list[FileKind] | None = None,
    doc_type: DocumentType | None = None,
    authority: SourceAuthority | None = None,
    status: DocumentStatus | None = None,
    include_archived: bool = False,
    limit: int = 50,
    cursor: str | None = None,
) -> DocumentPage:
    query: Select[Document] = select(Document).join(Document.source_file)
    if q:
        pattern = f"%{q.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Document.title).like(pattern),
                func.lower(Document.original_filename).like(pattern),
                func.lower(func.coalesce(Document.origin_ref, "")).like(pattern),
            )
        )
    if formats:
        query = query.where(SourceFile.mime_type.in_([MIME_TYPES[f] for f in formats]))
    if doc_type:
        query = query.where(Document.doc_type == doc_type)
    if authority:
        query = query.where(Document.authority == authority)
    if status:
        query = query.where(Document.status == status)
    elif not include_archived:
        query = query.where(Document.status != DocumentStatus.ARCHIVED)

    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0

    if cursor:
        when, last_id = _decode_cursor(cursor)
        query = query.where(
            or_(
                Document.imported_at < when,
                and_(Document.imported_at == when, Document.id < last_id),
            )
        )
    rows = session.scalars(
        query.options(joinedload(Document.source_file))
        .order_by(Document.imported_at.desc(), Document.id.desc())
        .limit(limit + 1)
    ).all()
    has_more = len(rows) > limit
    rows = rows[:limit]
    return DocumentPage(
        items=[to_summary(d) for d in rows],
        next_cursor=_encode_cursor(rows[-1]) if has_more and rows else None,
        total=total,
    )


def get_document(session: Session, document_id: uuid.UUID) -> Document | None:
    return session.scalars(
        select(Document).options(joinedload(Document.source_file)).where(Document.id == document_id)
    ).first()


def update_document(session: Session, doc: Document, changes: DocumentUpdate) -> Document:
    data = changes.model_dump(exclude_unset=True)
    before = {key: _plain(getattr(doc, key)) for key in data}
    for key, value in data.items():
        if key == "title" and value is not None:
            value = value.strip()
        setattr(doc, key, value)
    after = {key: _plain(getattr(doc, key)) for key in data}
    if before != after:
        audit.record(session, "document", doc.id, "updated", before=before, after=after)
    session.commit()
    return doc


def set_archived(session: Session, doc: Document, archived: bool) -> Document:
    before = doc.status
    if archived and doc.status != DocumentStatus.ARCHIVED:
        doc.status = DocumentStatus.ARCHIVED
    elif not archived and doc.status == DocumentStatus.ARCHIVED:
        # Retour à l'état d'import : la revue repartira de là (phases 2 et 3).
        doc.status = DocumentStatus.IMPORTED
    if doc.status != before:
        audit.record(
            session,
            "document",
            doc.id,
            "archived" if archived else "restored",
            before={"status": str(before)},
            after={"status": str(doc.status)},
        )
    session.commit()
    return doc


def _plain(value: object) -> object:
    return str(value) if value is not None and not isinstance(value, str) else value


def dashboard(session: Session) -> DashboardStats:
    def grouped(column: Any, *where: Any) -> dict[str, int]:
        query = select(column, func.count()).select_from(Document).join(Document.source_file)
        rows = session.execute(query.where(*where).group_by(column)).all()
        return {str(key): int(n) for key, n in rows}

    active = Document.status != DocumentStatus.ARCHIVED
    by_mime = grouped(SourceFile.mime_type, active)
    batches = session.scalars(
        select(ImportBatch).order_by(ImportBatch.started_at.desc()).limit(5)
    ).all()
    return DashboardStats(
        documents_total=sum(grouped(Document.status, active).values()),
        documents_archived=session.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.status == DocumentStatus.ARCHIVED)
        )
        or 0,
        by_status=grouped(Document.status),
        by_format={str(KIND_BY_MIME.get(m, m)): n for m, n in by_mime.items()},
        by_type=grouped(Document.doc_type, active),
        storage_files=session.scalar(select(func.count()).select_from(SourceFile)) or 0,
        storage_bytes=session.scalar(select(func.coalesce(func.sum(SourceFile.size_bytes), 0)))
        or 0,
        last_batches=[ImportBatchOut.model_validate(b) for b in batches],
    )
