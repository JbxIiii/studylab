"""Worker : exécute les tâches longues hors de l'API.

Lancement : `python -m app.jobs.worker` depuis le dossier backend.
"""

from __future__ import annotations

import logging
import os
import signal
import socket
import time
import traceback
from datetime import timedelta
from types import FrameType

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.db.migrations import current_revision, head_revision
from app.db.session import get_engine, get_sessionmaker
from app.jobs import queue
from app.jobs.handlers import get_handler

log = logging.getLogger("studylab.worker")


class Worker:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.worker_id = f"{socket.gethostname()}:{os.getpid()}"
        self._stopping = False

    def stop(self, *_args: object) -> None:
        log.info("Arrêt demandé, fin de la tâche en cours puis sortie.")
        self._stopping = True

    def heartbeat(self) -> None:
        path = self.settings.heartbeat_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.worker_id, encoding="utf-8")

    def wait_for_schema(self) -> None:
        """Le worker ne migre jamais la base : il attend que l'API l'ait fait."""
        head = head_revision(self.settings.resolved_database_url)
        while not self._stopping:
            try:
                if current_revision(get_engine()) == head:
                    return
            except Exception:  # base absente ou verrouillée : on réessaie
                log.debug("Base pas encore prête", exc_info=True)
            log.info("En attente de la migration de la base…")
            self.heartbeat()
            time.sleep(self.settings.worker_poll_seconds)

    def run_once(self, session: Session) -> bool:
        """Traite au plus une tâche. Renvoie True si une tâche a été traitée."""
        job = queue.claim_next(session, self.worker_id)
        if job is None:
            return False
        log.info("Tâche %s (%s), tentative %d", job.id, job.kind, job.attempts)
        try:
            handler = get_handler(job.kind)
            result = handler(session, dict(job.payload))
        except Exception as exc:
            session.rollback()
            log.warning("Échec de la tâche %s : %s", job.id, exc)
            queue.mark_failed(session, job.id, "".join(traceback.format_exception(exc)))
        else:
            queue.mark_succeeded(session, job.id, result)
        return True

    def run(self) -> None:
        self.heartbeat()
        self.wait_for_schema()
        with get_sessionmaker()() as session:
            requeued = queue.requeue_stale(session, timedelta(minutes=30))
            if requeued:
                log.info("%d tâche(s) interrompue(s) remise(s) en file", requeued)
        log.info("Worker %s prêt", self.worker_id)
        while not self._stopping:
            self.heartbeat()
            with get_sessionmaker()() as session:
                worked = self.run_once(session)
            if not worked:
                time.sleep(self.settings.worker_poll_seconds)


def main() -> None:
    settings = get_settings()
    configure_logging(settings.secret_values())
    settings.ensure_dirs()
    worker = Worker(settings)

    def _handle(signum: int, frame: FrameType | None) -> None:
        worker.stop()

    signal.signal(signal.SIGINT, _handle)
    signal.signal(signal.SIGTERM, _handle)
    worker.run()


if __name__ == "__main__":
    main()
