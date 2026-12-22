import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path.home() / ".disktrack" / "snapshots.db"


def _root_key(root: str) -> str:
    return str(Path(root).resolve())


def save_snapshot(root: str, files: dict[str, int]) -> int:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute("PRAGMA foreign_keys = ON")

        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY,
                    root TEXT NOT NULL,
                    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    snapshot_id INTEGER NOT NULL REFERENCES snapshots(id),
                    path TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    PRIMARY KEY (snapshot_id, path)
                )
            """)

            cursor = db.execute(
                "INSERT INTO snapshots (root) VALUES (?)",
                (_root_key(root),),
            )
            snapshot_id = cursor.lastrowid

            db.executemany(
                "INSERT INTO files (snapshot_id, path, size_bytes) VALUES (?, ?, ?)",
                ((snapshot_id, path, size) for path, size in files.items()),
            )

    return snapshot_id


def _open_history() -> sqlite3.Connection:
    return sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)


def load_snapshot(snapshot_id: int) -> tuple[str, dict[str, int]]:
    if not DB_PATH.exists():
        raise ValueError("No saved scans yet. Run the scan command first.")

    with closing(_open_history()) as db:
        row = db.execute(
            "SELECT root FROM snapshots WHERE id = ?",
            (snapshot_id,),
        ).fetchone()

        if row is None:
            raise ValueError(f"Scan #{snapshot_id} does not exist.")

        rows = db.execute(
            "SELECT path, size_bytes FROM files WHERE snapshot_id = ?",
            (snapshot_id,),
        )
        return row[0], dict(rows)


def latest_scan_ids(root: str) -> tuple[int, int]:
    """Return the two most recent saved IDs for root, older first."""
    rows = []
    if DB_PATH.exists():
        with closing(_open_history()) as db:
            rows = db.execute(
                "SELECT id FROM snapshots WHERE root = ? ORDER BY id DESC LIMIT 2",
                (_root_key(root),),
            ).fetchall()

    if len(rows) < 2:
        raise ValueError(
            f"Need at least two saved scans for {root}. Found {len(rows)}."
        )

    return rows[1][0], rows[0][0]
