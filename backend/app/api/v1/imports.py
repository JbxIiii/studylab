"""Import par lots : création du lot, envoi des fichiers par morceaux, clôture."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.errors import AppError
from app.core.config import get_settings
from app.db.session import get_session
from app.models import ImportBatch
from app.models.enums import ImportBatchStatus
from app.schemas.documents import ImportBatchDetail, ImportBatchOut, ImportFilesResult
from app.schemas.documents import ImportItemOut as ItemOut
from app.services import imports

router = APIRouter(prefix="/imports", tags=["import"])
SessionDep = Annotated[Session, Depends(get_session)]
MAX_FILES_PER_REQUEST = 50


def _batch_or_404(session: Session, batch_id: uuid.UUID) -> ImportBatch:
    batch = session.scalars(
        select(ImportBatch)
        .options(selectinload(ImportBatch.items))
        .where(ImportBatch.id == batch_id)
    ).first()
    if batch is None:
        raise AppError(404, "import_batch_not_found", "Lot d'import introuvable.")
    return batch


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ImportBatchOut)
def create_batch(session: SessionDep) -> ImportBatch:
    """Ouvre un lot d'import ; les fichiers sont ensuite envoyés par morceaux."""
    return imports.create_batch(session)


@router.get("", response_model=list[ImportBatchOut])
def list_batches(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[ImportBatch]:
    return list(
        session.scalars(select(ImportBatch).order_by(ImportBatch.started_at.desc()).limit(limit))
    )


@router.post("/{batch_id}/files", response_model=ImportFilesResult)
def upload_files(
    batch_id: uuid.UUID,
    session: SessionDep,
    files: Annotated[list[UploadFile], File(description="Fichiers à importer")],
    relative_paths: Annotated[
        list[str] | None,
        Form(description="Chemin de chaque fichier dans le dossier importé, dans le même ordre"),
    ] = None,
) -> ImportFilesResult:
    batch = _batch_or_404(session, batch_id)
    if batch.status != ImportBatchStatus.RUNNING:
        raise AppError(409, "import_batch_closed", "Ce lot d'import est déjà terminé.")
    if len(files) > MAX_FILES_PER_REQUEST:
        raise AppError(
            413, "too_many_files", f"Au plus {MAX_FILES_PER_REQUEST} fichiers par envoi."
        )
    paths = relative_paths or []
    if paths and len(paths) != len(files):
        raise AppError(
            422, "relative_paths_mismatch", "Il faut un chemin par fichier, dans le même ordre."
        )

    settings = get_settings()
    items = []
    for index, upload in enumerate(files):
        path = paths[index] if paths else None
        items.append(
            imports.import_file(session, settings, batch, upload.file, upload.filename, path)
        )
    return ImportFilesResult(batch_id=batch.id, items=[ItemOut.model_validate(i) for i in items])


@router.post("/{batch_id}/complete", response_model=ImportBatchDetail)
def complete_batch(batch_id: uuid.UUID, session: SessionDep) -> ImportBatch:
    batch = _batch_or_404(session, batch_id)
    if batch.status == ImportBatchStatus.RUNNING:
        imports.complete_batch(session, batch)
    return _batch_or_404(session, batch_id)


@router.get("/{batch_id}", response_model=ImportBatchDetail)
def get_batch(batch_id: uuid.UUID, session: SessionDep) -> ImportBatch:
    return _batch_or_404(session, batch_id)
