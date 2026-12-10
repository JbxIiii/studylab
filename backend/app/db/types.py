"""Types de colonnes portables entre SQLite et PostgreSQL."""

from __future__ import annotations

import enum
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Dialect, Enum, TypeDecorator


class UTCDateTime(TypeDecorator[datetime]):
    """Date et heure toujours en UTC, avec fuseau, quelle que soit la base.

    SQLite ne stocke pas les fuseaux : on écrit l'heure UTC sans fuseau et on le
    rétablit à la lecture. PostgreSQL utilise `timestamp with time zone`.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Les dates doivent porter un fuseau horaire (UTC).")
        value = value.astimezone(UTC)
        if dialect.name == "sqlite":
            return value.replace(tzinfo=None)
        return value

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


def utcnow() -> datetime:
    return datetime.now(UTC)


def str_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    """Liste de valeurs stockée en texte avec contrainte CHECK, sans type ENUM natif.

    Ajouter une valeur ne demande ainsi qu'une migration simple, sur les deux bases.
    """

    def values(cls: Any) -> list[str]:
        return [member.value for member in cls]

    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=values,
        validate_strings=True,
    )
