from __future__ import annotations

import getpass
import os
from pathlib import Path
import subprocess
import sys
import warnings


def main() -> int:
    """Run a Django management command with the local PostgreSQL database."""
    arguments = sys.argv[1:] or ["runserver"]
    if arguments == ["--help"] or arguments == ["-h"]:
        print("Usage: uv run python scripts/run_postgres.py [Django command]")
        print("Default command: runserver. Enter your database password privately.")
        return 0

    env = os.environ.copy()
    env.update({
        "BIZPULSE_DB_ENGINE": "postgres",
        "BIZPULSE_DB_NAME": env.get("BIZPULSE_DB_NAME", "bizpulse"),
        "BIZPULSE_DB_USER": env.get("BIZPULSE_DB_USER", "bizpulse_app"),
        "BIZPULSE_DB_HOST": env.get("BIZPULSE_DB_HOST", "127.0.0.1"),
        "BIZPULSE_DB_PORT": env.get("BIZPULSE_DB_PORT", "5432"),
    })
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("BizPulse PostgreSQL password: ")
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print("\nOpen an interactive terminal and try again.", file=sys.stderr)
        return 1

    if not password:
        print("A non-empty PostgreSQL password is required.", file=sys.stderr)
        return 1
    env["BIZPULSE_DB_PASSWORD"] = password
    del password

    backend = Path(__file__).resolve().parents[1]
    try:
        return subprocess.call(
            [sys.executable, str(backend / "manage.py"), *arguments],
            cwd=backend,
            env=env,
        )
    except KeyboardInterrupt:
        return 130
    finally:
        env.pop("BIZPULSE_DB_PASSWORD", None)


if __name__ == "__main__":
    raise SystemExit(main())

