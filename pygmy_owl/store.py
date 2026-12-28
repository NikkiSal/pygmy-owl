"""The owl's tree hole: saves bookmarks (and their tags) in a SQLite database."""

import json
import sqlite3
from datetime import date

import numpy as np

from pygmy_owl.deadlines import Deadline
from pygmy_owl.models import Bookmark
from pygmy_owl.tagger import BookmarkTags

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

CREATE_TAGS_TABLE = """
CREATE TABLE IF NOT EXISTS bookmark_tags (
    bookmark_id TEXT PRIMARY KEY REFERENCES bookmarks(id),
    category    TEXT NOT NULL,
    tags        TEXT NOT NULL,
    city        TEXT,
    summary     TEXT NOT NULL,
    has_deadline INTEGER NOT NULL
)
"""


CREATE_DEADLINES_TABLE = """
CREATE TABLE IF NOT EXISTS deadlines (
    bookmark_id TEXT PRIMARY KEY REFERENCES bookmarks(id),
    due_date    TEXT,
    what        TEXT NOT NULL
)
"""


CREATE_EMBEDDINGS_TABLE = """
CREATE TABLE IF NOT EXISTS embeddings (
    bookmark_id TEXT PRIMARY KEY REFERENCES bookmarks(id),
    model       TEXT NOT NULL,
    vector      BLOB NOT NULL
)
"""


def open_store(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(CREATE_TABLE)
    conn.execute(CREATE_TAGS_TABLE)
    conn.execute(CREATE_DEADLINES_TABLE)
    conn.execute(CREATE_EMBEDDINGS_TABLE)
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


def rows_to_bookmarks(rows: list[tuple]) -> list[Bookmark]:
    return [
        Bookmark(id=r[0], author=r[1], text=r[2], url=r[3], created_at=r[4], source=r[5])
        for r in rows
    ]


def untagged_bookmarks(conn: sqlite3.Connection) -> list[Bookmark]:
    rows = conn.execute(
        """
        SELECT b.id, b.author, b.text, b.url, b.created_at, b.source
        FROM bookmarks AS b
        LEFT JOIN bookmark_tags AS t ON t.bookmark_id = b.id
        WHERE t.bookmark_id IS NULL
        """
    ).fetchall()
    return rows_to_bookmarks(rows)


def save_tags(conn: sqlite3.Connection, bookmark_id: str, tags: BookmarkTags) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO bookmark_tags VALUES (?, ?, ?, ?, ?, ?)",
            (
                bookmark_id,
                tags.category,
                json.dumps(tags.tags),
                tags.city,
                tags.summary,
                tags.has_deadline,
            ),
        )


def category_counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT category, COUNT(*) FROM bookmark_tags GROUP BY category ORDER BY COUNT(*) DESC"
    ).fetchall()
    return dict(rows)


def existing_categories(conn: sqlite3.Connection) -> list[str]:
    return list(category_counts(conn))


def bookmarks_needing_deadline(conn: sqlite3.Connection) -> list[Bookmark]:
    rows = conn.execute(
        """
        SELECT b.id, b.author, b.text, b.url, b.created_at, b.source
        FROM bookmarks AS b
        JOIN bookmark_tags AS t ON t.bookmark_id = b.id
        LEFT JOIN deadlines AS d ON d.bookmark_id = b.id
        WHERE t.has_deadline = 1 AND d.bookmark_id IS NULL
        """
    ).fetchall()
    return rows_to_bookmarks(rows)


def save_deadline(conn: sqlite3.Connection, bookmark_id: str, deadline: Deadline) -> None:
    due = deadline.due_date.isoformat() if deadline.due_date else None
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO deadlines VALUES (?, ?, ?)",
            (bookmark_id, due, deadline.what),
        )


def upcoming_deadlines(conn: sqlite3.Connection, today: date) -> list[tuple[str, str, str]]:
    return conn.execute(
        """
        SELECT d.due_date, d.what, b.url
        FROM deadlines AS d
        JOIN bookmarks AS b ON b.id = d.bookmark_id
        WHERE d.due_date >= ?
        ORDER BY d.due_date
        """,
        (today.isoformat(),),
    ).fetchall()


def search_text(author: str, text: str, category: str, tags_json: str, city: str | None, summary: str) -> str:
    lines = [f"{category}: {summary}", "Tags: " + ", ".join(json.loads(tags_json))]
    if city:
        lines.append(f"City: {city}")
    lines.append(f"Post by @{author}: {text}")
    return "\n".join(lines)


def bookmarks_needing_embedding(conn: sqlite3.Connection, model: str) -> list[tuple[str, str]]:
    rows = conn.execute(
        """
        SELECT b.id, b.author, b.text, t.category, t.tags, t.city, t.summary
        FROM bookmarks AS b
        JOIN bookmark_tags AS t ON t.bookmark_id = b.id
        LEFT JOIN embeddings AS e ON e.bookmark_id = b.id
        WHERE e.bookmark_id IS NULL OR e.model != ?
        """,
        (model,),
    ).fetchall()
    return [(row[0], search_text(*row[1:])) for row in rows]


def save_embedding(conn: sqlite3.Connection, bookmark_id: str, model: str, vector: np.ndarray) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO embeddings VALUES (?, ?, ?)",
            (bookmark_id, model, vector.astype(np.float32).tobytes()),
        )


def load_embeddings(conn: sqlite3.Connection, model: str) -> list[tuple[str, np.ndarray]]:
    rows = conn.execute(
        "SELECT bookmark_id, vector FROM embeddings WHERE model = ?", (model,)
    ).fetchall()
    return [(bookmark_id, np.frombuffer(blob, dtype=np.float32)) for bookmark_id, blob in rows]


def bookmark_card(conn: sqlite3.Connection, bookmark_id: str) -> tuple[str, str, str]:
    return conn.execute(
        """
        SELECT t.category, t.summary, b.url
        FROM bookmarks AS b
        JOIN bookmark_tags AS t ON t.bookmark_id = b.id
        WHERE b.id = ?
        """,
        (bookmark_id,),
    ).fetchone()


def piles_with_summaries(conn: sqlite3.Connection) -> dict[str, list[tuple[str, str]]]:
    piles: dict[str, list[tuple[str, str]]] = {}
    rows = conn.execute(
        "SELECT category, bookmark_id, summary FROM bookmark_tags ORDER BY category, bookmark_id"
    ).fetchall()
    for category, bookmark_id, summary in rows:
        piles.setdefault(category, []).append((bookmark_id, summary))
    return piles


def merge_piles(conn: sqlite3.Connection, merge_away: str, into: str) -> int:
    with conn:
        conn.execute(
            """
            DELETE FROM embeddings WHERE bookmark_id IN
                (SELECT bookmark_id FROM bookmark_tags WHERE category = ?)
            """,
            (merge_away,),
        )
        changed = conn.execute(
            "UPDATE bookmark_tags SET category = ? WHERE category = ?", (into, merge_away)
        ).rowcount
    return changed


def move_bookmark(conn: sqlite3.Connection, bookmark_id: str, to_pile: str) -> int:
    with conn:
        conn.execute("DELETE FROM embeddings WHERE bookmark_id = ?", (bookmark_id,))
        changed = conn.execute(
            "UPDATE bookmark_tags SET category = ? WHERE bookmark_id = ?", (to_pile, bookmark_id)
        ).rowcount
    return changed
