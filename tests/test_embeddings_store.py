import numpy as np

from pygmy_owl.models import Bookmark
from pygmy_owl.store import (
    bookmarks_needing_embedding,
    load_embeddings,
    open_store,
    save_bookmarks,
    save_embedding,
    save_tags,
)
from pygmy_owl.tagger import BookmarkTags


def make_bookmark(id: str) -> Bookmark:
    return Bookmark(
        id=id,
        author="nyc_eats_bot",
        text=f"Slice number {id} is the best in town",
        url=f"https://x.com/nyc_eats_bot/status/{id}",
    )


def make_tags() -> BookmarkTags:
    return BookmarkTags(
        category="Restaurants",
        tags=["pizza", "cheap eats"],
        city="New York",
        summary="A great pizza slice",
        has_deadline=False,
    )


def test_only_tagged_bookmarks_need_embedding(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2")])
    save_tags(conn, "1", make_tags())

    needing = bookmarks_needing_embedding(conn, model="model-a")

    assert [bookmark_id for bookmark_id, _ in needing] == ["1"]
    text = needing[0][1]
    assert "Restaurants: A great pizza slice" in text
    assert "City: New York" in text
    assert "@nyc_eats_bot" in text


def test_vectors_survive_the_round_trip(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1")])
    save_tags(conn, "1", make_tags())
    vector = np.array([0.1, -0.2, 0.3], dtype=np.float32)

    save_embedding(conn, "1", "model-a", vector)

    [(bookmark_id, loaded)] = load_embeddings(conn, "model-a")
    assert bookmark_id == "1"
    assert np.array_equal(loaded, vector)
    assert bookmarks_needing_embedding(conn, "model-a") == []


def test_switching_models_means_embedding_again(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1")])
    save_tags(conn, "1", make_tags())
    save_embedding(conn, "1", "model-a", np.zeros(3, dtype=np.float32))

    assert [i for i, _ in bookmarks_needing_embedding(conn, "model-b")] == ["1"]
    assert load_embeddings(conn, "model-b") == []
