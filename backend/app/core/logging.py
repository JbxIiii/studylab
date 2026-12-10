"""Journalisation avec masquage systématique des secrets."""

from __future__ import annotations

import logging
from collections.abc import Iterable

MASK = "***"


class SecretMaskingFilter(logging.Filter):
    """Remplace toute valeur secrète connue par *** dans les messages journalisés."""

    def __init__(self, secrets: Iterable[str]) -> None:
        super().__init__()
        # Les plus longues d'abord, pour qu'un secret inclus dans un autre ne fuie pas.
        self._secrets = sorted({s for s in secrets if s}, key=len, reverse=True)

    def mask(self, text: str) -> str:
        for secret in self._secrets:
            text = text.replace(secret, MASK)
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        if not self._secrets:
            return True
        record.msg = self.mask(record.getMessage())
        record.args = None
        return True


def configure_logging(secrets: Iterable[str], level: int = logging.INFO) -> None:
    root = logging.getLogger()
    root.setLevel(level)
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s : %(message)s"))
        root.addHandler(handler)
    # La route /health lit la version du schéma à chaque appel : inutile de le journaliser.
    logging.getLogger("alembic.runtime.migration").setLevel(logging.WARNING)
    masking = SecretMaskingFilter(secrets)
    handlers: list[logging.Handler] = list(root.handlers)
    # Uvicorn installe ses propres gestionnaires : on les couvre aussi.
    for logger in logging.root.manager.loggerDict.values():
        if isinstance(logger, logging.Logger):
            handlers.extend(logger.handlers)
    for existing in handlers:
        existing.filters = [f for f in existing.filters if not isinstance(f, SecretMaskingFilter)]
        existing.addFilter(masking)
