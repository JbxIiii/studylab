"""Lance STUDYLAB L1 en une commande : migration de la base, API, worker et frontend.

Usage, depuis le dossier du projet :
    python scripts/dev.py            # tout lancer
    python scripts/dev.py --no-web   # API et worker seulement

Ctrl+C arrête les trois programmes.
"""

from __future__ import annotations

import argparse
import os
import signal
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = ROOT / ".venv"
COLORS = {"api": "\033[94m", "worker": "\033[95m", "web": "\033[96m"}
RESET = "\033[0m"


def venv_python() -> Path:
    if sys.platform == "win32":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def ensure_venv() -> None:
    """Relance ce script avec le Python de .venv s'il n'est pas déjà utilisé."""
    target = venv_python()
    if not target.exists():
        sys.exit("Environnement absent. Lance d'abord : python scripts/setup.py")
    if Path(sys.prefix).resolve() != VENV.resolve():
        if sys.platform == "win32":
            # Sous Windows, execv rendrait la main à la console : on attend l'enfant.
            sys.exit(subprocess.call([str(target), *sys.argv]))
        os.execv(str(target), [str(target), *sys.argv])


def pipe_output(name: str, process: subprocess.Popen[str]) -> None:
    color = COLORS.get(name, "") if sys.stdout.isatty() else ""
    reset = RESET if color else ""
    assert process.stdout is not None
    for line in process.stdout:
        print(f"{color}[{name:<6}]{reset} {line.rstrip()}", flush=True)


def start(name: str, cmd: list[str], cwd: Path) -> subprocess.Popen[str]:
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "FORCE_COLOR": "1"}
    process = subprocess.Popen(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        # Groupe de processus propre : on pourra arrêter aussi les sous-processus (npm → Vite).
        start_new_session=sys.platform != "win32",
    )
    threading.Thread(target=pipe_output, args=(name, process), daemon=True).start()
    return process


def stop(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    if sys.platform == "win32":
        # npm lance Vite dans un sous-processus : on arrête tout l'arbre.
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def _interrupt(_signum: int, _frame: object) -> None:
    raise KeyboardInterrupt


def main() -> None:
    ensure_venv()
    # Ctrl+C et l'arrêt demandé par le système déclenchent le même arrêt propre.
    signal.signal(signal.SIGINT, _interrupt)
    signal.signal(signal.SIGTERM, _interrupt)
    parser = argparse.ArgumentParser(description="Lance STUDYLAB L1")
    parser.add_argument("--no-web", action="store_true", help="ne pas lancer le frontend")
    parser.add_argument("--no-reload", action="store_true", help="API sans rechargement auto")
    args = parser.parse_args()

    python = sys.executable
    print("Migration de la base…", flush=True)
    subprocess.run([python, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True)

    api_cmd = [python, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
    if not args.no_reload:
        api_cmd += ["--reload", "--reload-dir", "app"]

    processes = {
        "api": start("api", api_cmd, BACKEND),
        "worker": start("worker", [python, "-m", "app.jobs.worker"], BACKEND),
    }
    if not args.no_web:
        npm = shutil.which("npm")
        if npm is None:
            sys.exit("npm est introuvable : installe Node.js 22 ou plus récent.")
        processes["web"] = start("web", [npm, "run", "dev"], FRONTEND)

    print(
        "\nSTUDYLAB L1 démarre.\n"
        "  Application : http://127.0.0.1:5173\n"
        "  API         : http://127.0.0.1:8000/docs\n"
        "Ctrl+C pour tout arrêter.\n",
        flush=True,
    )

    try:
        while True:
            for name, process in processes.items():
                if process.poll() is not None:
                    print(f"\n[{name}] s'est arrêté (code {process.returncode}). Arrêt général.")
                    raise KeyboardInterrupt
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes.values():
            stop(process)
        for process in processes.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                if sys.platform == "win32":
                    process.kill()
                else:
                    os.killpg(process.pid, signal.SIGKILL)
        print("Arrêté.")


if __name__ == "__main__":
    main()
