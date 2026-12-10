"""Couche 1 — fichiers originaux, documents logiques et imports."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, Timestamps, UUIDPrimaryKey
from app.db.types import UTCDateTime, str_enum, utcnow
from app.models.enums import (
    DocumentOrigin,
    DocumentStatus,
    DocumentType,
    ImportBatchStatus,
    ImportOutcome,
    SourceAuthority,
)


class SourceFile(UUIDPrimaryKey, CreatedAt, Base):
    """Fichier binaire immuable, rangé sous son empreinte. Jamais modifié."""

    __tablename__ = "source_files"
    __table_args__ = (
        CheckConstraint("length(sha256) = 64", name="sha256_length"),
        CheckConstraint("size_bytes >= 0", name="size_positive"),
    )

    sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    mime_type: Mapped[str] = mapped_column(String(127))
    extension: Mapped[str] = mapped_column(String(16))
    storage_key: Mapped[str] = mapped_column(String(255), unique=True)
    page_count: Mapped[int | None] = mapped_column(Integer)
    text_encoding: Mapped[str | None] = mapped_column(String(32))  # formats texte seulement

    documents: Mapped[list[Document]] = relationship(back_populates="source_file")


class DocumentGroup(UUIDPrimaryKey, CreatedAt, Base):
    """Même œuvre : versions successives ou formats différents d'un document."""

    __tablename__ = "document_groups"

    title: Mapped[str] = mapped_column(String(300))
    canonical_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("documents.id", use_alter=True, ondelete="SET NULL"),
    )

    documents: Mapped[list[Document]] = relationship(
        back_populates="group", foreign_keys="Document.group_id"
    )


class Document(UUIDPrimaryKey, Timestamps, Base):
    """Document logique importé ; pointe vers son fichier original."""

    __tablename__ = "documents"
    __table_args__ = (CheckConstraint("version_number >= 1", name="version_positive"),)

    source_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("source_files.id", ondelete="RESTRICT"), index=True
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("document_groups.id", ondelete="SET NULL"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="SET NULL")
    )

    title: Mapped[str] = mapped_column(String(300))
    original_filename: Mapped[str] = mapped_column(String(255))
    origin: Mapped[DocumentOrigin] = mapped_column(
        str_enum(DocumentOrigin, "document_origin"), default=DocumentOrigin.UPLOAD
    )
    origin_ref: Mapped[str | None] = mapped_column(String(1000))
    doc_type: Mapped[DocumentType] = mapped_column(
        str_enum(DocumentType, "document_type"), default=DocumentType.OTHER
    )
    authority: Mapped[SourceAuthority] = mapped_column(
        str_enum(SourceAuthority, "source_authority"), default=SourceAuthority.UNKNOWN
    )
    status: Mapped[DocumentStatus] = mapped_column(
        str_enum(DocumentStatus, "document_status"), default=DocumentStatus.IMPORTED, index=True
    )

    # Classement validé, recopié ici pour des requêtes simples.
    semester_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("semesters.id", ondelete="SET NULL"), index=True
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="SET NULL"), index=True
    )

    notes: Mapped[str | None] = mapped_column(Text)
    imported_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    source_file: Mapped[SourceFile] = relationship(back_populates="documents")
    group: Mapped[DocumentGroup | None] = relationship(
        back_populates="documents", foreign_keys=[group_id]
    )


class ImportBatch(UUIDPrimaryKey, Base):
    """Une session d'import de plusieurs fichiers."""

    __tablename__ = "import_batches"

    status: Mapped[ImportBatchStatus] = mapped_column(
        str_enum(ImportBatchStatus, "import_batch_status"), default=ImportBatchStatus.PENDING
    )
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    counts: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    items: Mapped[list[ImportItem]] = relationship(
        back_populates="batch", cascade="all, delete-orphan"
    )


class ImportItem(UUIDPrimaryKey, CreatedAt, Base):
    """Résultat de l'import d'un fichier déposé."""

    __tablename__ = "import_items"

    batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("import_batches.id", ondelete="CASCADE"), index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str | None] = mapped_column(String(64))
    outcome: Mapped[ImportOutcome | None] = mapped_column(str_enum(ImportOutcome, "import_outcome"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="SET NULL")
    )
    message: Mapped[str | None] = mapped_column(Text)

    batch: Mapped[ImportBatch] = relationship(back_populates="items")
