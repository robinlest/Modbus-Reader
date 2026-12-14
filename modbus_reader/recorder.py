"""Aufzeichnung von Messwerten in einer SQLite-Datei pro Projekt."""
from __future__ import annotations

import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT, device_name TEXT,
    started REAL, stopped REAL, interval_s REAL, note TEXT
);
CREATE TABLE IF NOT EXISTS samples (
    session_id INTEGER, ts REAL, point TEXT, value REAL, unit TEXT
);
CREATE INDEX IF NOT EXISTS idx_samples ON samples(session_id, point, ts);
"""


class Recorder:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(SCHEMA)

    def _db(self):
        return closing(sqlite3.connect(self.db_path, timeout=10))

    def start_session(self, device_id: str, device_name: str, interval_s: float, note: str = "") -> int:
        with _lock, self._db() as db:
            cur = db.execute(
                "INSERT INTO sessions(device_id, device_name, started, interval_s, note) VALUES (?,?,?,?,?)",
                (device_id, device_name, time.time(), interval_s, note))
            db.commit()
            return int(cur.lastrowid)

    def stop_session(self, session_id: int) -> None:
        with _lock, self._db() as db:
            db.execute("UPDATE sessions SET stopped=? WHERE id=?", (time.time(), session_id))
            db.commit()

    def add_samples(self, session_id: int, ts: float, values: list[tuple[str, float, str]]) -> None:
        rows = [(session_id, ts, name, float(v), unit) for name, v, unit in values]
        if not rows:
            return
        with _lock, self._db() as db:
            db.executemany("INSERT INTO samples VALUES (?,?,?,?,?)", rows)
            db.commit()

    def list_sessions(self) -> list[dict]:
        with self._db() as db:
            rows = db.execute(
                "SELECT s.id, s.device_id, s.device_name, s.started, s.stopped, s.interval_s, s.note, "
                "(SELECT COUNT(*) FROM samples WHERE session_id=s.id) FROM sessions s ORDER BY s.id DESC"
            ).fetchall()
        keys = ["id", "device_id", "device_name", "started", "stopped", "interval_s", "note", "samples"]
        return [dict(zip(keys, r)) for r in rows]

    def points(self, session_id: int) -> list[tuple[str, str]]:
        with self._db() as db:
            return db.execute(
                "SELECT point, MAX(unit) FROM samples WHERE session_id=? GROUP BY point ORDER BY MIN(rowid)",
                (session_id,)).fetchall()

    def samples(self, session_id: int, point: str | None = None) -> list[tuple[float, str, float]]:
        with self._db() as db:
            if point:
                return db.execute(
                    "SELECT ts, point, value FROM samples WHERE session_id=? AND point=? ORDER BY ts",
                    (session_id, point)).fetchall()
            return db.execute(
                "SELECT ts, point, value FROM samples WHERE session_id=? ORDER BY ts, point",
                (session_id,)).fetchall()

    def delete_session(self, session_id: int) -> None:
        with _lock, self._db() as db:
            db.execute("DELETE FROM samples WHERE session_id=?", (session_id,))
            db.execute("DELETE FROM sessions WHERE id=?", (session_id,))
            db.commit()
