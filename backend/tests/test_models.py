"""Contraintes du modèle, vérifiées par la base elle-même."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.models import Document, ExtractionRun, Semester, SourceFile, Subject
from app.models.enums import DocumentStatus, SourceAuthority


def _source_file(content: bytes = b"original") -> SourceFile:
    digest = hashlib.sha256(content).hexdigest()
    return SourceFile(
        sha256=digest,
        size_bytes=len(content),
        mime_type="application/pdf",
        extension="pdf",
        storage_key=f"{digest[:2]}/{digest[2:4]}/{digest}.pdf",
    )


def _document(source: SourceFile) -> Document:
    return Document(source_file=source, title="Chapitre 1", original_filename="chap1.pdf")


def test_document_defaults(session: Session) -> None:
    doc = _document(_source_file())
    session.add(doc)
    session.commit()
    assert doc.status == DocumentStatus.IMPORTED
    assert doc.authority == SourceAuthority.UNKNOWN
    assert doc.version_number == 1
    assert doc.imported_at.tzinfo is not None


def test_same_bytes_cannot_be_stored_twice(session: Session) -> None:
    session.add(_source_file(b"meme contenu"))
    session.commit()
    duplicate = _source_file(b"meme contenu")
    duplicate.storage_key = "autre/chemin.pdf"
    session.add(duplicate)
    with pytest.raises(IntegrityError):
        session.commit()


def test_foreign_keys_are_enforced(session: Session) -> None:
    session.add(
        Document(
            source_file_id=uuid.uuid4(),
            title="Orphelin",
            original_filename="orphelin.pdf",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_original_file_cannot_be_deleted_while_used(session: Session) -> None:
    source = _source_file()
    session.add(_document(source))
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(text("DELETE FROM source_files"))
        session.commit()


def test_status_values_are_checked_by_the_database(session: Session) -> None:
    source = _source_file()
    session.add(_document(source))
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(text("UPDATE documents SET status = 'n_importe_quoi'"))
        session.commit()


def test_only_one_current_extraction_per_document(session: Session) -> None:
    doc = _document(_source_file())
    session.add(doc)
    session.flush()
    for _ in range(2):
        session.add(
            ExtractionRun(
                document_id=doc.id, extractor_name="test", extractor_version="1", is_current=False
            )
        )
    session.commit()  # plusieurs extractions anciennes : autorisé
    session.add(
        ExtractionRun(
            document_id=doc.id, extractor_name="a", extractor_version="1", is_current=True
        )
    )
    session.commit()
    session.add(
        ExtractionRun(
            document_id=doc.id, extractor_name="b", extractor_version="1", is_current=True
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_dates_are_stored_and_returned_in_utc(session: Session) -> None:
    paris_winter = timezone(timedelta(hours=1))
    moment = datetime(2026, 12, 10, 9, 30, tzinfo=paris_winter)
    doc = _document(_source_file())
    doc.imported_at = moment
    session.add(doc)
    session.commit()
    session.expire_all()
    reloaded = session.get_one(Document, doc.id)
    assert reloaded.imported_at == moment
    assert reloaded.imported_at.utcoffset() == timedelta(0)


def test_naive_dates_are_refused(session: Session) -> None:
    doc = _document(_source_file())
    doc.imported_at = datetime(2026, 12, 10, 9, 30)  # sans fuseau
    session.add(doc)
    with pytest.raises(StatementError):
        session.commit()


def test_subject_names_are_unique_within_a_semester(session: Session) -> None:
    s2 = Semester(code="S2", label="Semestre 2", academic_year="2026-2027")
    session.add_all([Subject(semester=s2, name="Thermochimie"), Subject(semester=s2, name="RDM")])
    session.commit()
    session.add(Subject(semester=s2, name="Thermochimie"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_now_helper_is_aware() -> None:
    from app.db.types import utcnow

    assert utcnow().tzinfo is UTC
