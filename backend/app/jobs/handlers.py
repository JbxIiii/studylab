"""Registre des types de tâches. Chaque phase y ajoute les siennes (extraction, doublons…)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

Handler = Callable[[Session, dict[str, Any]], dict[str, Any] | None]

_HANDLERS: dict[str, Handler] = {}


class UnknownJobKind(Exception):
    pass


def register(kind: str) -> Callable[[Handler], Handler]:
    def decorator(func: Handler) -> Handler:
        if kind in _HANDLERS:
            raise ValueError(f"Type de tâche déjà enregistré : {kind}")
        _HANDLERS[kind] = func
        return func

    return decorator


def get_handler(kind: str) -> Handler:
    try:
        return _HANDLERS[kind]
    except KeyError as exc:
        raise UnknownJobKind(f"Aucun gestionnaire pour la tâche « {kind} »") from exc


@register("system.ping")
def ping(_session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Tâche de diagnostic : vérifie que le worker tourne de bout en bout."""
    return {"pong": True, "echo": payload.get("echo")}
