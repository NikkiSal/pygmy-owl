"""Turns text into vectors with a small model that runs on your own computer."""

from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
CACHE_DIR = "data/models"


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    return TextEmbedding(MODEL_NAME, cache_dir=CACHE_DIR)


def embed_bookmarks(texts: list[str]) -> list[np.ndarray]:
    if not texts:
        return []
    return list(get_model().passage_embed(texts))


def embed_query(query: str) -> np.ndarray:
    return next(iter(get_model().query_embed(query)))
