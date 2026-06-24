"""SQLite persistence for audit runs.

Stores a compact summary of each run plus its pages and issues so the user
can browse past audits. The full per-page object graph is not persisted;
storage is for history/trend purposes, exports use the live report.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from . import config
from .models import AuditReport

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    start_url     TEXT NOT NULL,
    base_domain   TEXT,
    started_at    TEXT,
    finished_at   TEXT,
    duration      REAL,
    pages_crawled INTEGER,
    info          INTEGER DEFAULT 0,
    warning       INTEGER DEFAULT 0,
    error         INTEGER DEFAULT 0,
    critical      INTEGER DEFAULT 0,
    uses_https    INTEGER,
    ssl_valid     INTEGER,
    robots_found  INTEGER,
    sitemap_found INTEGER,
    broken_links  INTEGER
);

CREATE TABLE IF NOT EXISTS pages (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    url           TEXT,
    status        INTEGER,
    response_time REAL,
    size_bytes    INTEGER,
    title         TEXT,
    issue_count   INTEGER
);

CREATE TABLE IF NOT EXISTS issues (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id    INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    category  TEXT,
    code      TEXT,
    severity  TEXT,
    url       TEXT,
    message   TEXT,
    detail    TEXT
);
"""


class Storage:
    """Thin wrapper around the SQLite database file."""

    def __init__(self, db_path: Path | None = None):
        config.ensure_app_dir()
        self.db_path = db_path or config.DB_PATH
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript(_SCHEMA)
            conn.commit()

    # -- writes -------------------------------------------------------------

    def save_report(self, report: AuditReport) -> int:
        """Persist a full report and return the new run id."""
        counts = report.issue_counts()
        with closing(self._connect()) as conn:
            cur = conn.execute(
                """INSERT INTO runs (
                    start_url, base_domain, started_at, finished_at, duration,
                    pages_crawled, info, warning, error, critical,
                    uses_https, ssl_valid, robots_found, sitemap_found,
                    broken_links
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    report.start_url, report.base_domain, report.started_at,
                    report.finished_at, report.duration, report.pages_crawled,
                    counts["info"], counts["warning"], counts["error"],
                    counts["critical"],
                    int(report.ssl.uses_https), int(report.ssl.valid),
                    int(bool(report.robots and report.robots.found)),
                    int(bool(report.sitemap and report.sitemap.found)),
                    len(report.broken_links),
                ),
            )
            run_id = cur.lastrowid

            conn.executemany(
                """INSERT INTO pages (
                    run_id, url, status, response_time, size_bytes,
                    title, issue_count
                ) VALUES (?,?,?,?,?,?,?)""",
                [
                    (run_id, p.url, p.status, p.response_time, p.size_bytes,
                     p.title, len(p.issues))
                    for p in report.pages
                ],
            )

            conn.executemany(
                """INSERT INTO issues (
                    run_id, category, code, severity, url, message, detail
                ) VALUES (?,?,?,?,?,?,?)""",
                [
                    (run_id, i.category, i.code, i.severity.value,
                     i.url, i.message, i.detail)
                    for i in report.all_issues
                ],
            )
            conn.commit()
            return run_id

    def delete_run(self, run_id: int) -> None:
        with closing(self._connect()) as conn:
            conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
            conn.commit()

    # -- reads --------------------------------------------------------------

    def list_runs(self, limit: int = 100) -> list[sqlite3.Row]:
        with closing(self._connect()) as conn:
            return conn.execute(
                "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()

    def get_issues(self, run_id: int) -> list[sqlite3.Row]:
        with closing(self._connect()) as conn:
            return conn.execute(
                "SELECT * FROM issues WHERE run_id = ?", (run_id,)
            ).fetchall()

    def get_pages(self, run_id: int) -> list[sqlite3.Row]:
        with closing(self._connect()) as conn:
            return conn.execute(
                "SELECT * FROM pages WHERE run_id = ?", (run_id,)
            ).fetchall()
