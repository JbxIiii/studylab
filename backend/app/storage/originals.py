"""Stockage des fichiers originaux, adressé par empreinte SHA-256.

Chemin : originals/ab/cd/<empreinte>.<ext>. Un fichier rangé ici n'est plus jamais
modifié : il est mis en lecture seule et son nom ne dépend que de son contenu.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path


class StorageError(Exception):
    pass


class OriginalStore:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    @staticmethod
    def key_for(sha256: str, extension: str) -> str:
        if len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256):
            raise StorageError("Empreinte SHA-256 invalide")
        if not extension.isalnum():
            raise StorageError("Extension invalide")
        return f"{sha256[:2]}/{sha256[2:4]}/{sha256}.{extension}"

    def path_for(self, storage_key: str) -> Path:
        path = (self.root / storage_key).resolve()
        if not path.is_relative_to(self.root):
            raise StorageError("Clé de stockage hors du dossier des originaux")
        return path

    def put(self, temp_file: Path, sha256: str, extension: str) -> str:
        """Range le fichier temporaire sous son empreinte et renvoie sa clé de stockage."""
        key = self.key_for(sha256, extension)
        target = self.path_for(key)
        if target.exists():
            # Même empreinte, même contenu : le fichier est déjà là, on garde l'existant.
            temp_file.unlink(missing_ok=True)
            return key
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(temp_file, target)
        target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        return key

    def exists(self, storage_key: str) -> bool:
        return self.path_for(storage_key).is_file()
