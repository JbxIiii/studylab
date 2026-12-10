"""Les migrations produisent exactement le schéma décrit par les modèles."""

from __future__ import annotations

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext

import app.models  # noqa: F401
from app.db.base import Base
from app.db.migrations import alembic_config, current_revision, head_revision
from app.db.session import get_engine


def test_schema_matches_models(migrated: str) -> None:
    with get_engine().connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def test_migrations_go_down_and_up_again(migrated: str) -> None:
    config = alembic_config(migrated)
    command.downgrade(config, "base")
    assert current_revision(get_engine()) is None
    command.upgrade(config, "head")
    assert current_revision(get_engine()) == head_revision(migrated)


def test_all_tables_of_phase_0_exist(migrated: str) -> None:
    expected = {
        "source_files",
        "documents",
        "document_groups",
        "import_batches",
        "import_items",
        "extraction_runs",
        "segments",
        "segment_corrections",
        "extraction_issues",
        "jobs",
        "semesters",
        "subjects",
        "chapters",
        "classifications",
        "audit_log",
    }
    assert expected <= set(Base.metadata.tables)
