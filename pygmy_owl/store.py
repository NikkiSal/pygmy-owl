"""The owl's tree hole: saves bookmarks in a SQLite database."""

import sqlite3

from pygmy_owl.models import Bookmark

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS bookmarks (
    id         TEXT PRIMARY KEY,
    author     TEXT NOT NULL,
    text       TEXT NOT NULL,
    url        TEXT NOT NULL,
    created_at TEXT,
    source     TEXT NOT NULL
)
"""


def open_store(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(CREATE_TABLE)
    return conn


def save_bookmarks(conn: sqlite3.Connection, bookmarks: list[Bookmark]) -> int:
    before = count_bookmarks(conn)
    with conn:
        conn.executemany(
            "INSERT OR IGNORE INTO bookmarks VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    b.id,
                    b.author,
                    b.text,
                    str(b.url),
                    b.created_at.isoformat() if b.created_at else None,
                    b.source,
                )
                for b in bookmarks
            ],
        )
    return count_bookmarks(conn) - before


def count_bookmarks(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM bookmarks").fetchone()[0]
