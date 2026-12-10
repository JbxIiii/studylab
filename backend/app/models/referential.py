"""Couche 3 — semestres, matières, chapitres et classement."""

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
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, UUIDPrimaryKey
from app.db.types import UTCDateTime, str_enum
from app.models.enums import (
    ChapterOrigin,
    ClassificationMethod,
    ClassificationStatus,
    ClassificationTarget,
    ValidationStatus,
)


class Semester(UUIDPrimaryKey, Base):
    __tablename__ = "semesters"

    code: Mapped[str] = mapped_column(String(16), unique=True)  # S1, S2…
    label: Mapped[str] = mapped_column(String(120))
    academic_year: Mapped[str | None] = mapped_column(String(16))  # 2026-2027
    order: Mapped[int] = mapped_column(Integer, default=0)

    subjects: Mapped[list[Subject]] = relationship(
        back_populates="semester", order_by="Subject.order"
    )


class Subject(UUIDPrimaryKey, Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("semester_id", "name"),)

    semester_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("semesters.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str | None] = mapped_column(String(60))
    code: Mapped[str | None] = mapped_column(String(32))
    credits: Mapped[int | None] = mapped_column(Integer)
    order: Mapped[int] = mapped_column(Integer, default=0)

    semester: Mapped[Semester] = relationship(back_populates="subjects")
    chapters: Mapped[list[Chapter]] = relationship(
        back_populates="subject", order_by="Chapter.order"
    )


class Chapter(UUIDPrimaryKey, Base):
    __tablename__ = "chapters"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    number: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(300))
    origin: Mapped[ChapterOrigin] = mapped_column(
        str_enum(ChapterOrigin, "chapter_origin"), default=ChapterOrigin.MANUAL
    )
    expected: Mapped[bool] = mapped_column(Boolean, default=False)  # prévu par le programme
    order: Mapped[int] = mapped_column(Integer, default=0)
    validation_status: Mapped[ValidationStatus] = mapped_column(
        str_enum(ValidationStatus, "validation_status"), default=ValidationStatus.DRAFT
    )

    subject: Mapped[Subject] = relationship(back_populates="chapters")


class Classification(UUIDPrimaryKey, CreatedAt, Base):
    """Proposition ou décision de classement, avec ses preuves.

    La valeur validée est recopiée sur l'objet classé ; cette table garde l'historique.
    """

    __tablename__ = "classifications"
    __table_args__ = (
        Index("ix_classifications_target", "target_type", "target_id"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    )

    target_type: Mapped[ClassificationTarget] = mapped_column(
        str_enum(ClassificationTarget, "classification_target")
    )
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    semester_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("semesters.id", ondelete="SET NULL")
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="SET NULL")
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL")
    )
    content_type: Mapped[str | None] = mapped_column(String(32))
    method: Mapped[ClassificationMethod] = mapped_column(
        str_enum(ClassificationMethod, "classification_method")
    )
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[ClassificationStatus] = mapped_column(
        str_enum(ClassificationStatus, "classification_status"),
        default=ClassificationStatus.PROPOSED,
        index=True,
    )
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
