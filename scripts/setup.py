"""Installation de STUDYLAB L1 (Windows, macOS, Linux).

Usage, depuis le dossier du projet :
    python scripts/setup.py

Crée l'environnement Python (.venv), installe le backend et le frontend,
et prépare le fichier .env s'il n'existe pas encore.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
MIN_PYTHON = (3, 11)
MIN_NODE = (22, 12)


def venv_python() -> Path:
    if sys.platform == "win32":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(cmd: list[str], cwd: Path = ROOT) -> None:
    print(f"\n> {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def check_node() -> str:
    node = shutil.which("node")
    npm = shutil.which("npm")
    if not node or not npm:
        sys.exit("Node.js est introuvable. Installe Node.js 22 (LTS) ou plus récent, puis relance.")
    version = subprocess.run([node, "--version"], capture_output=True, text=True, check=True)
    parts = tuple(int(p) for p in version.stdout.strip().lstrip("v").split(".")[:2])
    if parts < MIN_NODE:
        found = version.stdout.strip()
        sys.exit(f"Node.js {found} est trop ancien : il faut 22.12 ou plus récent.")
    return npm


def main() -> None:
    if sys.version_info < MIN_PYTHON:
        sys.exit("Python 3.11 ou plus récent est nécessaire.")
    npm = check_node()

    if not venv_python().exists():
        run([sys.executable, "-m", "venv", str(VENV)])
    python = str(venv_python())
    run([python, "-m", "pip", "install", "--upgrade", "pip"])
    run([python, "-m", "pip", "install", "-e", ".[dev]"], cwd=ROOT / "backend")
    run([npm, "install"], cwd=ROOT / "frontend")

    env_file = ROOT / ".env"
    if not env_file.exists():
        shutil.copyfile(ROOT / ".env.example", env_file)
        print("\nFichier .env créé à partir de .env.example.")

    for tool, phase in (("pandoc", "2 (conversion des DOCX)"), ("tesseract", "8 (OCR)")):
        if shutil.which(tool) is None:
            print(f"Remarque : {tool} n'est pas installé ; il servira à la phase {phase}.")

    print("\nInstallation terminée. Lance l'application avec : python scripts/dev.py")


if __name__ == "__main__":
    main()
