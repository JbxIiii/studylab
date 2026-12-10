"""Fixtures communes.

Par défaut, chaque test tourne sur une base SQLite neuve dans un dossier temporaire.
Avec STUDYLAB_TEST_DATABASE_URL (par exemple une base PostgreSQL), les mêmes tests
tournent sur cette base, remise à zéro par les migrations avant chaque test.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import session as db_session
from app.db.migrations import alembic_config, upgrade_to_head

TEST_DATABASE_URL = os.environ.get("STUDYLAB_TEST_DATABASE_URL")


def _clear_caches() -> None:
    get_settings.cache_clear()
    if db_session.get_engine.cache_info().currsize:
        db_session.get_engine().dispose()
    db_session.get_engine.cache_clear()
    db_session.get_sessionmaker.cache_clear()


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Données dans un dossier temporaire, aucune clé API réelle, caches vidés."""
    monkeypatch.setenv("STUDYLAB_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if TEST_DATABASE_URL:
        monkeypatch.setenv("STUDYLAB_DATABASE_URL", TEST_DATABASE_URL)
    else:
        monkeypatch.delenv("STUDYLAB_DATABASE_URL", raising=False)
    _clear_caches()
    if TEST_DATABASE_URL:
        command.downgrade(alembic_config(TEST_DATABASE_URL), "base")
    yield tmp_path / "data"
    _clear_caches()


@pytest.fixture
def migrated() -> str:
    url = get_settings().resolved_database_url
    upgrade_to_head(url)
    return url


@pytest.fixture
def session(migrated: str) -> Iterator[Session]:
    with db_session.get_sessionmaker()() as s:
        yield s


@pytest.fixture
def client() -> Iterator[TestClient]:
    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c
