from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    DocumentOrigin,
    DocumentStatus,
    DocumentType,
    ImportBatchStatus,
    ImportOutcome,
    SourceAuthority,
)
from app.services.formats import FileKind


class SourceFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sha256: str
    size_bytes: int
    mime_type: str
    extension: str
    page_count: int | None
    text_encoding: str | None


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    original_filename: str
    format: FileKind
    doc_type: DocumentType
    authority: SourceAuthority
    status: DocumentStatus
    origin: DocumentOrigin
    origin_ref: str | None
    size_bytes: int
    page_count: int | None
    imported_at: datetime


class DocumentDetail(DocumentSummary):
    notes: str | None
    updated_at: datetime
    source_file: SourceFileOut


class DocumentPage(BaseModel):
    items: list[DocumentSummary]
    next_cursor: str | None
    total: int


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    doc_type: DocumentType | None = None
    authority: SourceAuthority | None = None
    notes: str | None = Field(default=None, max_length=10_000)


class DocumentText(BaseModel):
    format: FileKind
    encoding: str
    content: str


class ImportItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    sha256: str | None
    outcome: ImportOutcome | None
    document_id: uuid.UUID | None
    message: str | None


class ImportBatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: ImportBatchStatus
    started_at: datetime
    finished_at: datetime | None
    counts: dict[str, int]


class ImportBatchDetail(ImportBatchOut):
    items: list[ImportItemOut]


class ImportFilesResult(BaseModel):
    batch_id: uuid.UUID
    items: list[ImportItemOut]


class DashboardStats(BaseModel):
    documents_total: int
    documents_archived: int
    by_status: dict[str, int]
    by_format: dict[str, int]
    by_type: dict[str, int]
    storage_files: int
    storage_bytes: int
    last_batches: list[ImportBatchOut]
