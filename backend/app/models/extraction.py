"""Couche 2 — extractions versionnées, segments, corrections en surcouche, alertes, tâches."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, UUIDPrimaryKey
from app.db.types import UTCDateTime, str_enum, utcnow
from app.models.enums import (
    ExtractionStatus,
    IssueCode,
    IssueSeverity,
    IssueStatus,
    JobStatus,
    SegmentKind,
)


class ExtractionRun(UUIDPrimaryKey, CreatedAt, Base):
    """Une extraction d'un document par un outil donné. Jamais écrasée : on en crée une autre."""

    __tablename__ = "extraction_runs"
    __table_args__ = (
        # Une seule extraction courante par document.
        Index(
            "uq_extraction_runs_current_per_document",
            "document_id",
            unique=True,
            sqlite_where=text("is_current = 1"),
            postgresql_where=text("is_current"),
        ),
        CheckConstraint(
            "quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 1)",
            name="quality_score_range",
        ),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    extractor_name: Mapped[str] = mapped_column(String(64))
    extractor_version: Mapped[str] = mapped_column(String(32))
    profile_name: Mapped[str | None] = mapped_column(String(64))
    options: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[ExtractionStatus] = mapped_column(
        str_enum(ExtractionStatus, "extraction_status"), default=ExtractionStatus.PENDING
    )
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    stats: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    quality_score: Mapped[float | None] = mapped_column(Float)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    validated_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    segments: Mapped[list[Segment]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="Segment.order_index"
    )
    issues: Mapped[list[ExtractionIssue]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class Segment(UUIDPrimaryKey, Base):
    """Unité de texte extraite, avec son repère dans l'original.

    `text_raw` est le texte tel qu'extrait et n'est jamais modifié ; `text_norm` sert
    à la recherche et aux doublons. Le repère (`locator`) contient selon le format :
    page, page_end, bbox, section_path, line_start, line_end.
    """

    __tablename__ = "segments"
    __table_args__ = (
        UniqueConstraint("run_id", "order_index"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("extraction_runs.id", ondelete="CASCADE"), index=True
    )
    order_index: Mapped[int] = mapped_column(Integer)
    kind: Mapped[SegmentKind] = mapped_column(str_enum(SegmentKind, "segment_kind"))
    level: Mapped[int | None] = mapped_column(Integer)
    text_raw: Mapped[str] = mapped_column(Text)
    text_norm: Mapped[str] = mapped_column(Text)
    content_rich: Mapped[str | None] = mapped_column(Text)
    code_language: Mapped[str | None] = mapped_column(String(32))
    locator: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    flags: Mapped[list[str]] = mapped_column(JSON, default=list)
    text_hash: Mapped[str] = mapped_column(String(64), index=True)
    simhash: Mapped[str | None] = mapped_column(String(16))

    run: Mapped[ExtractionRun] = relationship(back_populates="segments")
    corrections: Mapped[list[SegmentCorrection]] = relationship(
        back_populates="segment", foreign_keys="SegmentCorrection.segment_id"
    )


class SegmentCorrection(UUIDPrimaryKey, CreatedAt, Base):
    """Correction humaine stockée à part : l'extraction reste intacte."""

    __tablename__ = "segment_corrections"

    segment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("segments.id", ondelete="RESTRICT"), index=True
    )
    corrected_text: Mapped[str] = mapped_column(Text)
    corrected_rich: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    superseded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("segment_corrections.id", ondelete="SET NULL")
    )

    segment: Mapped[Segment] = relationship(back_populates="corrections", foreign_keys=[segment_id])


class ExtractionIssue(UUIDPrimaryKey, CreatedAt, Base):
    """Alerte d'extraction, visible dans l'écran À valider jusqu'à son traitement."""

    __tablename__ = "extraction_issues"

    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("extraction_runs.id", ondelete="CASCADE"), index=True
    )
    segment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("segments.id", ondelete="SET NULL")
    )
    severity: Mapped[IssueSeverity] = mapped_column(str_enum(IssueSeverity, "issue_severity"))
    code: Mapped[IssueCode] = mapped_column(str_enum(IssueCode, "issue_code"))
    message: Mapped[str] = mapped_column(Text)
    locator: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[IssueStatus] = mapped_column(
        str_enum(IssueStatus, "issue_status"), default=IssueStatus.OPEN, index=True
    )
    note: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    run: Mapped[ExtractionRun] = relationship(back_populates="issues")


class Job(UUIDPrimaryKey, CreatedAt, Base):
    """Tâche de fond exécutée par le worker (file stockée en base, sans Redis)."""

    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_status_run_after", "status", "run_after"),
        CheckConstraint("attempts >= 0", name="attempts_positive"),
    )

    kind: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[JobStatus] = mapped_column(
        str_enum(JobStatus, "job_status"), default=JobStatus.PENDING
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    run_after: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    locked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    locked_by: Mapped[str | None] = mapped_column(String(128))
    last_error: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
