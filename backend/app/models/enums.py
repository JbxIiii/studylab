"""Listes de valeurs du modèle. Identifiants en anglais ; libellés français dans l'interface."""

from __future__ import annotations

from enum import StrEnum


# Couche 1 — Originaux et imports
class DocumentOrigin(StrEnum):
    UPLOAD = "upload"
    CLAUDE_DOC_EXPORT = "claude_doc_export"
    PROJECT_FOLDER = "project_folder"


class DocumentType(StrEnum):
    COURSE = "course"
    EXERCISES = "exercises"  # TD, feuilles d'exercices
    SOLUTIONS = "solutions"  # corrigés
    SUMMARY = "summary"
    STUDY_PLAN = "study_plan"
    SYLLABUS = "syllabus"  # description du module, scénario pédagogique
    EXAM = "exam"
    OTHER = "other"


class SourceAuthority(StrEnum):
    """Nature de la source : un document rédigé avec Claude n'est jamais le cours officiel."""

    OFFICIAL = "official"
    CLAUDE_AUTHORED = "claude_authored"
    PERSONAL = "personal"
    UNKNOWN = "unknown"


class DocumentStatus(StrEnum):
    IMPORTED = "imported"
    EXTRACTING = "extracting"
    EXTRACTED = "extracted"
    IN_REVIEW = "in_review"
    VALIDATED = "validated"
    FAILED = "failed"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class ImportBatchStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"


class ImportOutcome(StrEnum):
    NEW = "new"
    EXACT_DUPLICATE = "exact_duplicate"
    PROBABLE_DUPLICATE = "probable_duplicate"
    NEW_VERSION = "new_version"
    REJECTED = "rejected"
    FAILED = "failed"


# Couche 2 — Extraction
class ExtractionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class SegmentKind(StrEnum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    CODE = "code"
    FORMULA = "formula"
    IMAGE = "image"
    CAPTION = "caption"
    OTHER = "other"


class IssueSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class IssueCode(StrEnum):
    EMPTY_PAGE = "empty_page"
    LOW_OCR_CONFIDENCE = "low_ocr_confidence"
    UNCERTAIN_TABLE = "uncertain_table"
    UNRECOGNIZED_FORMULA = "unrecognized_formula"
    MATH_UNICODE = "math_unicode"
    ENCODING = "encoding"
    IMAGE_NOT_DESCRIBED = "image_not_described"
    CODE_TO_CHECK = "code_to_check"
    PAGE_NOT_COVERED = "page_not_covered"
    PROTECTED = "protected"
    TRUNCATED = "truncated"
    UNRECOGNIZED_STRUCTURE = "unrecognized_structure"


class IssueStatus(StrEnum):
    OPEN = "open"
    FIXED = "fixed"
    ACCEPTED = "accepted"
    IGNORED = "ignored"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


# Couche 3 — Référentiel et classement
class ChapterOrigin(StrEnum):
    SYLLABUS = "syllabus"
    DETECTED = "detected"
    MANUAL = "manual"


class ValidationStatus(StrEnum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    VALIDATED = "validated"
    REJECTED = "rejected"


class ClassificationTarget(StrEnum):
    DOCUMENT = "document"
    SEGMENT = "segment"
    EXERCISE = "exercise"
    CONTENT_BLOCK = "content_block"


class ClassificationMethod(StrEnum):
    RULE = "rule"
    PROFILE = "profile"
    AI = "ai"
    MANUAL = "manual"


class ClassificationStatus(StrEnum):
    PROPOSED = "proposed"
    VALIDATED = "validated"
    REJECTED = "rejected"


# Journal
class Actor(StrEnum):
    USER = "user"
    SYSTEM = "system"
    AI = "ai"
