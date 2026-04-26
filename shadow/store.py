"""SQLite-backed event store for shadows.

A shadow file lives next to its target as `.<name>.shadow` and contains the
full history of states the target has passed through, classified by intent.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import time
from typing import Any, Iterable, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file TEXT NOT NULL,
    ts REAL NOT NULL,
    kind TEXT NOT NULL,
    content_hash TEXT,
    content TEXT,
    size INTEGER,
    intent TEXT,
    meta TEXT
);
CREATE INDEX IF NOT EXISTS idx_file ON events(file);
CREATE INDEX IF NOT EXISTS idx_ts ON events(ts);
CREATE INDEX IF NOT EXISTS idx_hash ON events(content_hash);
"""


def shadow_path_for(target: pathlib.Path) -> pathlib.Path:
    target = pathlib.Path(target).resolve()
    return target.parent / f".{target.name}.shadow"


def open_store(target: pathlib.Path) -> sqlite3.Connection:
    p = shadow_path_for(target)
    conn = sqlite3.connect(p)
    conn.executescript(SCHEMA)
    return conn


def record_event(
    conn: sqlite3.Connection,
    file: pathlib.Path,
    kind: str,
    content: Optional[str] = None,
    intent: Optional[str] = None,
    meta: Optional[dict] = None,
    ts: Optional[float] = None,
) -> int:
    h = hashlib.sha1(content.encode("utf-8", errors="replace")).hexdigest() if content is not None else None
    cur = conn.execute(
        "INSERT INTO events (file, ts, kind, content_hash, content, size, intent, meta) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (
            str(pathlib.Path(file).resolve()),
            ts if ts is not None else time.time(),
            kind,
            h,
            content,
            len(content) if content is not None else 0,
            intent,
            json.dumps(meta) if meta else None,
        ),
    )
    conn.commit()
    return cur.lastrowid


def fetch_events(
    conn: sqlite3.Connection,
    file: Optional[pathlib.Path] = None,
    limit: Optional[int] = None,
) -> list[tuple]:
    q = "SELECT id, file, ts, kind, content_hash, content, size, intent, meta FROM events"
    args: list[Any] = []
    if file is not None:
        q += " WHERE file=?"
        args.append(str(pathlib.Path(file).resolve()))
    q += " ORDER BY ts ASC"
    if limit:
        q += f" LIMIT {int(limit)}"
    return conn.execute(q, args).fetchall()


def hashes_seen(conn: sqlite3.Connection, file: pathlib.Path) -> set[str]:
    rows = conn.execute(
        "SELECT content_hash FROM events WHERE file=? AND content_hash IS NOT NULL",
        (str(pathlib.Path(file).resolve()),),
    ).fetchall()
    return {r[0] for r in rows}
