"""État de l'application : base, schéma, worker et outils externes."""

from __future__ import annotations

import shutil
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app.core.config import get_settings
from app.db.migrations import current_revision, head_revision
from app.db.session import get_engine
from app.schemas.health import DatabaseHealth, HealthResponse, ToolsHealth, WorkerHealth

router = APIRouter(tags=["système"])


def _database_health() -> DatabaseHealth:
    settings = get_settings()
    engine = get_engine()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        revision = current_revision(engine)
        head = head_revision(settings.resolved_database_url)
        return DatabaseHealth(
            ok=True,
            dialect=engine.dialect.name,
            schema_revision=revision,
            schema_up_to_date=revision is not None and revision == head,
        )
    except Exception:  # la route de santé ne doit jamais planter
        return DatabaseHealth(
            ok=False, dialect=engine.dialect.name, schema_revision=None, schema_up_to_date=False
        )


def _worker_health() -> WorkerHealth:
    settings = get_settings()
    path = settings.heartbeat_file
    if not path.exists():
        return WorkerHealth(alive=False, last_seen=None)
    last_seen = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
    age = (datetime.now(UTC) - last_seen).total_seconds()
    return WorkerHealth(alive=age <= settings.worker_heartbeat_stale_seconds, last_seen=last_seen)


@router.get("/health", response_model=HealthResponse, summary="État de l'application")
def health() -> HealthResponse:
    settings = get_settings()
    database = _database_health()
    worker = _worker_health()
    tools = ToolsHealth(
        pandoc=shutil.which("pandoc") is not None,
        tesseract=shutil.which("tesseract") is not None,
    )
    healthy = database.ok and database.schema_up_to_date and worker.alive
    return HealthResponse(
        status="ok" if healthy else "degraded",
        app=settings.app_name,
        version=__version__,
        database=database,
        worker=worker,
        tools=tools,
    )
