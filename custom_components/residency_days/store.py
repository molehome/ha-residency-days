"""SQLite storage. Only country codes and time zones are stored, never coordinates."""

from __future__ import annotations

from datetime import UTC, date, datetime
import os
from pathlib import Path
import sqlite3
import threading

from .engine.timeline import Exclusion, ManualDay, Observation

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS observations (
    person TEXT NOT NULL,
    ts INTEGER NOT NULL,
    country TEXT,
    tz TEXT,
    source TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS obs_person_ts ON observations(person, ts);
CREATE TABLE IF NOT EXISTS manual_days (
    person TEXT NOT NULL,
    day TEXT NOT NULL,
    country TEXT NOT NULL,
    whole_day INTEGER NOT NULL DEFAULT 1,
    note TEXT,
    PRIMARY KEY (person, day, country)
);
CREATE TABLE IF NOT EXISTS exclusions (
    person TEXT NOT NULL,
    day TEXT NOT NULL,
    country TEXT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (person, day, country)
);
"""
SCHEMA_VERSION = "1"


class Store:
    """Thread-safe wrapper; every method is blocking and must run in an executor."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None

    def _db(self) -> sqlite3.Connection:
        if self._conn is None:
            if not self.path.exists():
                # Location history is personal data: create the file readable by its owner only.
                fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
                os.close(fd)
            self._conn = sqlite3.connect(self.path, check_same_thread=False)
            self._conn.executescript(SCHEMA)
            self._conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
            self._conn.commit()
        return self._conn

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    # observations ----------------------------------------------------------

    def add_observation(self, person: str, ob: Observation, source: str) -> None:
        with self._lock:
            db = self._db()
            db.execute(
                "INSERT INTO observations(person, ts, country, tz, source) VALUES (?, ?, ?, ?, ?)",
                (person, int(ob.ts.timestamp()), ob.country, ob.tz, source),
            )
            db.commit()

    def observations(self, person: str, since: datetime | None = None) -> list[Observation]:
        with self._lock:
            rows = (
                self._db()
                .execute(
                    "SELECT ts, country, tz FROM observations WHERE person = ? AND ts >= ? ORDER BY ts",
                    (person, int(since.timestamp()) if since else 0),
                )
                .fetchall()
            )
        return [Observation(datetime.fromtimestamp(ts, UTC), c, tz) for ts, c, tz in rows]

    def last_observation(self, person: str) -> tuple[Observation, str] | None:
        with self._lock:
            row = (
                self._db()
                .execute(
                    "SELECT ts, country, tz, source FROM observations WHERE person = ? ORDER BY ts DESC LIMIT 1",
                    (person,),
                )
                .fetchone()
            )
        if row is None:
            return None
        return Observation(datetime.fromtimestamp(row[0], UTC), row[1], row[2]), row[3]

    def first_observation_ts(self, person: str) -> datetime | None:
        with self._lock:
            row = self._db().execute("SELECT MIN(ts) FROM observations WHERE person = ?", (person,)).fetchone()
        return datetime.fromtimestamp(row[0], UTC) if row and row[0] is not None else None

    def count_observations(self, person: str) -> int:
        with self._lock:
            return self._db().execute("SELECT COUNT(*) FROM observations WHERE person = ?", (person,)).fetchone()[0]

    # manual days -----------------------------------------------------------

    def set_manual_days(self, person: str, days: list[date], country: str, whole_day: bool, note: str | None) -> None:
        with self._lock:
            db = self._db()
            if whole_day:
                # A whole day can only be in one country: the latest entry replaces earlier whole-day entries.
                db.executemany(
                    "DELETE FROM manual_days WHERE person = ? AND day = ? AND whole_day = 1 AND country != ?",
                    [(person, d.isoformat(), country) for d in days],
                )
            db.executemany(
                "INSERT OR REPLACE INTO manual_days(person, day, country, whole_day, note) VALUES (?, ?, ?, ?, ?)",
                [(person, d.isoformat(), country, int(whole_day), note) for d in days],
            )
            db.commit()

    def remove_manual_days(self, person: str, days: list[date]) -> int:
        with self._lock:
            db = self._db()
            cur = db.executemany(
                "DELETE FROM manual_days WHERE person = ? AND day = ?",
                [(person, d.isoformat()) for d in days],
            )
            db.commit()
            return cur.rowcount

    def manual_days(self, person: str) -> list[ManualDay]:
        with self._lock:
            rows = (
                self._db()
                .execute("SELECT day, country, whole_day FROM manual_days WHERE person = ?", (person,))
                .fetchall()
            )
        return [ManualDay(date.fromisoformat(d), c, bool(w)) for d, c, w in rows]

    # exclusions ------------------------------------------------------------

    def set_exclusions(self, person: str, days: list[date], country: str, reason: str) -> None:
        with self._lock:
            db = self._db()
            db.executemany(
                "INSERT OR REPLACE INTO exclusions(person, day, country, reason) VALUES (?, ?, ?, ?)",
                [(person, d.isoformat(), country, reason) for d in days],
            )
            db.commit()

    def remove_exclusions(self, person: str, days: list[date], country: str | None) -> int:
        with self._lock:
            db = self._db()
            if country:
                params = [(person, d.isoformat(), country) for d in days]
                cur = db.executemany("DELETE FROM exclusions WHERE person = ? AND day = ? AND country = ?", params)
            else:
                cur = db.executemany(
                    "DELETE FROM exclusions WHERE person = ? AND day = ?",
                    [(person, d.isoformat()) for d in days],
                )
            db.commit()
            return cur.rowcount

    def exclusions(self, person: str) -> list[Exclusion]:
        with self._lock:
            rows = (
                self._db().execute("SELECT day, country, reason FROM exclusions WHERE person = ?", (person,)).fetchall()
            )
        return [Exclusion(date.fromisoformat(d), c, r) for d, c, r in rows]

    # deletion --------------------------------------------------------------

    def delete_person(self, person: str) -> int:
        """Delete everything stored for ``person``. Returns the number of rows removed."""
        with self._lock:
            db = self._db()
            n = db.execute("DELETE FROM observations WHERE person = ?", (person,)).rowcount
            n += db.execute("DELETE FROM manual_days WHERE person = ?", (person,)).rowcount
            n += db.execute("DELETE FROM exclusions WHERE person = ?", (person,)).rowcount
            db.commit()
            db.execute("VACUUM")
            return n
