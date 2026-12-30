"""Create a consistent private snapshot of the local SQLite database."""
from datetime import datetime
from pathlib import Path
import sqlite3

backend = Path(__file__).resolve().parent.parent
source = backend / "db.sqlite3"
if not source.is_file():
    raise SystemExit("SQLite database not found.")
directory = backend / "backups"
directory.mkdir(exist_ok=True)
target = directory / f"bizpulse-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3"
with sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True) as original:
    with sqlite3.connect(target) as backup:
        original.backup(backup)
        result = backup.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise SystemExit("Backup integrity check failed.")
print(f"Backup verified: {target.name}")

