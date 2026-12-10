from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DatabaseHealth(BaseModel):
    ok: bool
    dialect: str
    schema_revision: str | None
    schema_up_to_date: bool


class WorkerHealth(BaseModel):
    alive: bool
    last_seen: datetime | None


class ToolsHealth(BaseModel):
    pandoc: bool
    tesseract: bool


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app: str
    version: str
    database: DatabaseHealth
    worker: WorkerHealth
    tools: ToolsHealth
