"""Modèles SQLAlchemy. Importer ce paquet enregistre toutes les tables dans Base.metadata."""

from app.models.audit import AuditLog
from app.models.documents import Document, DocumentGroup, ImportBatch, ImportItem, SourceFile
from app.models.extraction import ExtractionIssue, ExtractionRun, Job, Segment, SegmentCorrection
from app.models.referential import Chapter, Classification, Semester, Subject

__all__ = [
    "AuditLog",
    "Chapter",
    "Classification",
    "Document",
    "DocumentGroup",
    "ExtractionIssue",
    "ExtractionRun",
    "ImportBatch",
    "ImportItem",
    "Job",
    "Segment",
    "SegmentCorrection",
    "Semester",
    "SourceFile",
    "Subject",
]
