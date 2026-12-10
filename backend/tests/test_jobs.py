from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.types import utcnow
from app.jobs import queue
from app.jobs.handlers import register
from app.jobs.worker import Worker
from app.models import Job
from app.models.enums import JobStatus


@register("test.always_fails")
def _always_fails(_session: Session, _payload: dict[str, Any]) -> None:
    raise RuntimeError("panne simulée")


def test_worker_runs_a_job_end_to_end(session: Session) -> None:
    job = queue.enqueue(session, "system.ping", {"echo": "bonjour"})
    session.commit()

    worker = Worker(get_settings())
    assert worker.run_once(session) is True
    session.refresh(job)
    assert job.status == JobStatus.SUCCEEDED
    assert job.result == {"pong": True, "echo": "bonjour"}
    assert job.attempts == 1
    assert worker.run_once(session) is False  # plus rien à faire


def test_failed_job_is_retried_then_marked_failed(session: Session) -> None:
    job = queue.enqueue(session, "test.always_fails", max_attempts=2)
    session.commit()
    worker = Worker(get_settings())

    assert worker.run_once(session) is True
    session.refresh(job)
    assert job.status == JobStatus.PENDING  # nouvelle tentative programmée plus tard
    assert job.run_after > utcnow()
    assert "panne simulée" in (job.last_error or "")

    job.run_after = utcnow() - timedelta(seconds=1)
    session.commit()
    assert worker.run_once(session) is True
    session.refresh(job)
    assert job.status == JobStatus.FAILED
    assert job.attempts == 2


def test_unknown_job_kind_fails_cleanly(session: Session) -> None:
    job = queue.enqueue(session, "inconnu", max_attempts=1)
    session.commit()
    Worker(get_settings()).run_once(session)
    session.refresh(job)
    assert job.status == JobStatus.FAILED
    assert "inconnu" in (job.last_error or "")


def test_a_job_is_claimed_only_once(session: Session) -> None:
    queue.enqueue(session, "system.ping")
    session.commit()
    first = queue.claim_next(session, "worker-a")
    second = queue.claim_next(session, "worker-b")
    assert first is not None
    assert second is None


def test_interrupted_jobs_are_requeued(session: Session) -> None:
    job = Job(kind="system.ping", status=JobStatus.RUNNING, locked_at=utcnow() - timedelta(hours=1))
    session.add(job)
    session.commit()
    assert queue.requeue_stale(session, timedelta(minutes=30)) == 1
    session.refresh(job)
    assert job.status == JobStatus.PENDING
