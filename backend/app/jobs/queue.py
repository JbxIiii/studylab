"""File de tâches stockée en base.

Une tâche est réservée par une mise à jour conditionnelle (statut pending → running) :
si deux workers tentent la même tâche, un seul voit sa mise à jour réussir. Ce
mécanisme fonctionne à l'identique sur SQLite et sur PostgreSQL.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.types import utcnow
from app.models import Job
from app.models.enums import JobStatus


def enqueue(
    session: Session,
    kind: str,
    payload: dict[str, Any] | None = None,
    *,
    max_attempts: int = 3,
    run_after: datetime | None = None,
) -> Job:
    job = Job(
        kind=kind,
        payload=payload or {},
        max_attempts=max_attempts,
        run_after=run_after or utcnow(),
    )
    session.add(job)
    session.flush()
    return job


def claim_next(session: Session, worker_id: str) -> Job | None:
    """Réserve la plus ancienne tâche prête, ou renvoie None."""
    now = utcnow()
    candidates = session.scalars(
        select(Job.id)
        .where(Job.status == JobStatus.PENDING, Job.run_after <= now)
        .order_by(Job.created_at)
        .limit(5)
    ).all()
    for job_id in candidates:
        result = session.execute(
            update(Job)
            .where(Job.id == job_id, Job.status == JobStatus.PENDING)
            .values(
                status=JobStatus.RUNNING,
                locked_at=now,
                locked_by=worker_id,
                attempts=Job.attempts + 1,
            )
            .execution_options(synchronize_session=False)
        )
        session.commit()
        if result.rowcount == 1:  # type: ignore[attr-defined]
            return session.get(Job, job_id, populate_existing=True)
    return None


def mark_succeeded(session: Session, job_id: uuid.UUID, result: dict[str, Any] | None) -> None:
    job = session.get_one(Job, job_id)
    job.status = JobStatus.SUCCEEDED
    job.result = result
    job.finished_at = utcnow()
    job.last_error = None
    session.commit()


def mark_failed(session: Session, job_id: uuid.UUID, error: str) -> None:
    """Échec : nouvelle tentative avec attente croissante, ou échec définitif."""
    job = session.get_one(Job, job_id)
    job.last_error = error[:4000]
    job.locked_at = None
    job.locked_by = None
    if job.attempts < job.max_attempts:
        job.status = JobStatus.PENDING
        job.run_after = utcnow() + timedelta(seconds=10 * 2 ** (job.attempts - 1))
    else:
        job.status = JobStatus.FAILED
        job.finished_at = utcnow()
    session.commit()


def requeue_stale(session: Session, older_than: timedelta) -> int:
    """Remet en file les tâches restées « running » après un arrêt brutal du worker."""
    limit = utcnow() - older_than
    result = session.execute(
        update(Job)
        .where(Job.status == JobStatus.RUNNING, Job.locked_at < limit)
        .values(status=JobStatus.PENDING, locked_at=None, locked_by=None)
        .execution_options(synchronize_session=False)
    )
    session.commit()
    return int(result.rowcount)  # type: ignore[attr-defined]
