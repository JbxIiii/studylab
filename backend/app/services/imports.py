"""Import de fichiers : étapes 1 à 4 du processus (réception, contrôles, doublon exact, stockage).

Chaque fichier est traité dans sa propre transaction : un fichier refusé ou en échec
n'empêche jamais l'import des autres.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
import uuid
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.types import utcnow
from app.models import Document, ImportBatch, ImportItem, SourceFile
from app.models.enums import (
    Actor,
    DocumentOrigin,
    DocumentStatus,
    ImportBatchStatus,
    ImportOutcome,
)
from app.services import audit
from app.services.formats import FormatInfo, RejectedFile, detect, title_from_filename
from app.storage.originals import OriginalStore

log = logging.getLogger("studylab.imports")

CHUNK = 1024 * 1024


class BatchClosed(Exception):
    pass


def clean_filename(name: str | None) -> str:
    """Garde le seul nom du fichier, sans chemin ni caractères de contrôle."""
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = unicodedata.normalize("NFC", name)
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()
    return (name or "sans-nom")[:255]


def clean_relative_path(path: str | None) -> str | None:
    """Chemin relatif du fichier dans le dossier importé, sans « .. » ni racine."""
    if not path:
        return None
    path = unicodedata.normalize("NFC", path.replace("\\", "/"))
    parts = [p for p in PurePosixPath(path).parts if p not in ("", ".", "..", "/")]
    parts = [re.sub(r"[\x00-\x1f]", "", p) for p in parts]
    cleaned = "/".join(p for p in parts if p)
    return cleaned[:1000] or None


def create_batch(session: Session) -> ImportBatch:
    batch = ImportBatch(status=ImportBatchStatus.RUNNING, counts={})
    session.add(batch)
    session.commit()
    return batch


def _receive(stream: BinaryIO, settings: Settings) -> tuple[Path, str, int]:
    """Écrit le flux dans un fichier temporaire en calculant l'empreinte et la taille."""
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)
    temp = settings.tmp_dir / f"{uuid.uuid4().hex}.part"
    digest = hashlib.sha256()
    size = 0
    try:
        with temp.open("wb") as out:
            while chunk := stream.read(CHUNK):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise RejectedFile(
                        "file_too_large",
                        f"Fichier trop volumineux (plus de {settings.max_upload_mb} Mo).",
                    )
                digest.update(chunk)
                out.write(chunk)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    return temp, digest.hexdigest(), size


def _existing_document(session: Session, source: SourceFile) -> Document | None:
    return session.scalars(
        select(Document)
        .where(Document.source_file_id == source.id)
        .order_by((Document.status == DocumentStatus.ARCHIVED).asc(), Document.imported_at)
        .limit(1)
    ).first()


def import_file(
    session: Session,
    settings: Settings,
    batch: ImportBatch,
    stream: BinaryIO,
    filename: str | None,
    relative_path: str | None = None,
) -> ImportItem:
    if batch.status != ImportBatchStatus.RUNNING:
        raise BatchClosed("Ce lot d'import est déjà terminé.")

    name = clean_filename(filename)
    rel_path = clean_relative_path(relative_path)
    item = ImportItem(batch_id=batch.id, original_filename=name)
    temp: Path | None = None

    try:
        temp, sha256, size = _receive(stream, settings)
        item.sha256 = sha256
        info = detect(temp, name)

        existing = session.scalars(select(SourceFile).where(SourceFile.sha256 == sha256)).first()
        if existing is not None:
            doc = _existing_document(session, existing)
            item.outcome = ImportOutcome.EXACT_DUPLICATE
            item.document_id = doc.id if doc else None
            item.message = (
                f"Fichier identique déjà importé : « {doc.title} »." if doc else "Déjà importé."
            )
        else:
            document = _store_new(session, settings, temp, sha256, size, info, name, rel_path)
            temp = None  # le fichier a été déplacé dans le stockage
            item.outcome = ImportOutcome.NEW
            item.document_id = document.id
            item.message = " ".join(info.notes) or None
    except RejectedFile as exc:
        session.rollback()
        item.outcome = ImportOutcome.REJECTED
        item.message = exc.message
    except IntegrityError:
        # Le même contenu vient d'être importé en parallèle : c'est un doublon exact.
        session.rollback()
        item.outcome = ImportOutcome.EXACT_DUPLICATE
        item.message = "Fichier identique importé au même moment."
    except Exception:
        session.rollback()
        log.exception("Échec de l'import de %s", name)
        item.outcome = ImportOutcome.FAILED
        item.message = "Erreur inattendue pendant l'import ; le fichier n'a pas été enregistré."
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)

    session.add(item)
    session.commit()
    return item


def _store_new(
    session: Session,
    settings: Settings,
    temp: Path,
    sha256: str,
    size: int,
    info: FormatInfo,
    filename: str,
    relative_path: str | None,
) -> Document:
    store = OriginalStore(settings.originals_dir)
    key = store.put(temp, sha256, info.extension)
    source = SourceFile(
        sha256=sha256,
        size_bytes=size,
        mime_type=info.mime_type,
        extension=info.extension,
        storage_key=key,
        page_count=info.page_count,
        text_encoding=info.text_encoding,
    )
    document = Document(
        source_file=source,
        title=info.title or title_from_filename(filename),
        original_filename=filename,
        origin=DocumentOrigin.PROJECT_FOLDER if relative_path else DocumentOrigin.UPLOAD,
        origin_ref=relative_path,
        status=DocumentStatus.IMPORTED,
    )
    session.add(document)
    session.flush()
    audit.record(
        session,
        "document",
        document.id,
        "imported",
        after={"title": document.title, "sha256": sha256, "origin_ref": relative_path},
        actor=Actor.USER,
    )
    return document


def complete_batch(session: Session, batch: ImportBatch) -> ImportBatch:
    rows = session.execute(
        select(ImportItem.outcome, func.count())
        .where(ImportItem.batch_id == batch.id)
        .group_by(ImportItem.outcome)
    ).all()
    counts = {str(outcome): int(n) for outcome, n in rows if outcome is not None}
    problems = counts.get(ImportOutcome.REJECTED, 0) + counts.get(ImportOutcome.FAILED, 0)
    batch.counts = counts
    batch.status = (
        ImportBatchStatus.COMPLETED_WITH_ERRORS if problems else ImportBatchStatus.COMPLETED
    )
    batch.finished_at = utcnow()
    session.commit()
    return batch
