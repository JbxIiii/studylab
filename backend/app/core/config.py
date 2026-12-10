"""Configuration de l'application, lue dans l'environnement et le fichier .env.

Les clés API sont des `SecretStr` : elles ne s'affichent ni dans les journaux,
ni dans les représentations des objets, et aucune route ne les renvoie.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="STUDYLAB_",
        env_file=(REPO_ROOT / ".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "STUDYLAB L1"
    environment: str = "development"

    # Réseau : l'API n'écoute que sur la machine locale par défaut.
    host: str = "127.0.0.1"
    port: int = 8000
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]

    # Stockage : base, originaux, aperçus et sauvegardes vivent hors du dépôt Git.
    data_dir: Path = REPO_ROOT / "data"
    database_url: str | None = None

    # Import
    max_upload_mb: int = 100

    # Worker
    worker_poll_seconds: float = 2.0
    worker_heartbeat_stale_seconds: int = 30

    # Clés des fournisseurs d'IA, sans préfixe, comme le veulent les SDK officiels.
    anthropic_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("ANTHROPIC_API_KEY", "STUDYLAB_ANTHROPIC_API_KEY"),
    )
    openai_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("OPENAI_API_KEY", "STUDYLAB_OPENAI_API_KEY")
    )

    @field_validator("anthropic_api_key", "openai_api_key", mode="before")
    @classmethod
    def _empty_key_is_none(cls, value: object) -> object:
        # Une ligne « ANTHROPIC_API_KEY= » laissée vide dans .env signifie « pas de clé ».
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite:///{(self.data_dir / 'studylab.db').as_posix()}"

    @property
    def originals_dir(self) -> Path:
        return self.data_dir / "originals"

    @property
    def tmp_dir(self) -> Path:
        return self.data_dir / "tmp"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def heartbeat_file(self) -> Path:
        return self.data_dir / "worker.heartbeat"

    def secret_values(self) -> list[str]:
        """Valeurs à masquer dans les journaux."""
        secrets = [self.anthropic_api_key, self.openai_api_key]
        return [s.get_secret_value() for s in secrets if s and s.get_secret_value()]

    def ensure_dirs(self) -> None:
        for path in (self.data_dir, self.originals_dir, self.tmp_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
