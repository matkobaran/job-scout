"""SQLite state: every job we've seen, and which profile was already notified about which job.

Plain `sqlite3` from the stdlib — two tables don't need an ORM.
"""

import sqlite3
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from job_scout.models import Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,      -- "<source>:<source id>"
    source      TEXT NOT NULL,
    data        TEXT NOT NULL,         -- the whole Job as JSON
    first_seen  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notifications (
    job_id      TEXT NOT NULL REFERENCES jobs(id),
    profile     TEXT NOT NULL,
    sent_at     TEXT NOT NULL,
    PRIMARY KEY (job_id, profile)
);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def known_ids(conn: sqlite3.Connection, source: str | None = None) -> set[str]:
    if source is None:
        rows = conn.execute("SELECT id FROM jobs")
    else:
        rows = conn.execute("SELECT id FROM jobs WHERE source = ?", (source,))
    return {row[0] for row in rows}


def store_new(conn: sqlite3.Connection, jobs: Iterable[Job]) -> list[Job]:
    """Insert jobs not seen before and return only those. Idempotent: running it twice
    with the same input returns [] the second time."""
    now = datetime.now(UTC).isoformat()
    new: list[Job] = []
    with conn:  # one transaction
        for job in jobs:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO jobs (id, source, data, first_seen) VALUES (?, ?, ?, ?)",
                (job.id, job.source, job.model_dump_json(), now),
            )
            if cursor.rowcount == 1:
                new.append(job)
    return new


def unnotified(conn: sqlite3.Connection, profile: str, since: datetime | None = None) -> list[Job]:
    """Jobs this profile hasn't been told about yet (optionally only those first seen after
    `since`), newest first."""
    query = """
        SELECT data FROM jobs
        WHERE id NOT IN (SELECT job_id FROM notifications WHERE profile = ?)
    """
    params: list[str] = [profile]
    if since is not None:
        query += " AND first_seen >= ?"
        params.append(since.isoformat())
    jobs = [Job.model_validate_json(row[0]) for row in conn.execute(query, params)]
    return sorted(jobs, key=lambda j: j.published_at, reverse=True)


def mark_notified(conn: sqlite3.Connection, job_id: str, profile: str) -> None:
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO notifications (job_id, profile, sent_at) VALUES (?, ?, ?)",
            (job_id, profile, datetime.now(UTC).isoformat()),
        )
