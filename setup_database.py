"""Download the Chinook sample SQLite database.

Chinook is a small music-store database (artists, albums, tracks, customers,
invoices). Running this once creates ``chinook.db`` in the project root.

    python setup_database.py
"""
from __future__ import annotations

import sqlite3
import sys
import urllib.request
from pathlib import Path

URL = (
    "https://github.com/lerocha/chinook-database/raw/master/"
    "ChinookDatabase/DataSources/Chinook_Sqlite.sqlite"
)
DEST = Path(__file__).parent / "chinook.db"


def main() -> int:
    if DEST.exists():
        print(f"{DEST.name} already exists — nothing to do.")
        return 0

    print(f"Downloading Chinook database to {DEST} ...")
    try:
        urllib.request.urlretrieve(URL, DEST)
    except Exception as exc:  # noqa: BLE001
        print(f"Download failed: {exc}", file=sys.stderr)
        return 1

    # Sanity check.
    with sqlite3.connect(DEST) as conn:
        tables = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table'"
        ).fetchone()[0]
    print(f"Done. {tables} tables ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
