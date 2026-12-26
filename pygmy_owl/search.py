"""Finds bookmarks by meaning: compare the question's vector with every bookmark's vector."""

import sqlite3

import numpy as np

from pygmy_owl.embedder import MODEL_NAME, embed_query
from pygmy_owl.store import bookmark_card, load_embeddings


def rank_by_meaning(
    query_vector: np.ndarray, stored: list[tuple[str, np.ndarray]], limit: int
) -> list[tuple[str, float]]:
    if not stored:
        return []
    ids = [bookmark_id for bookmark_id, _ in stored]
    matrix = np.stack([vector for _, vector in stored])

    scores = matrix @ query_vector / (
        np.linalg.norm(matrix, axis=1) * np.linalg.norm(query_vector)
    )

    best_first = np.argsort(scores)[::-1][:limit]
    return [(ids[i], float(scores[i])) for i in best_first]


def search_bookmarks(
    conn: sqlite3.Connection, query: str, limit: int = 5
) -> list[tuple[float, str, str, str]]:
    stored = load_embeddings(conn, MODEL_NAME)
    ranked = rank_by_meaning(embed_query(query), stored, limit)
    return [(score, *bookmark_card(conn, bookmark_id)) for bookmark_id, score in ranked]
