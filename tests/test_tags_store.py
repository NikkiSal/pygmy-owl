from pygmy_owl.models import Bookmark
from pygmy_owl.store import (
    category_counts,
    existing_categories,
    open_store,
    save_bookmarks,
    save_tags,
    untagged_bookmarks,
)
from pygmy_owl.tagger import BookmarkTags


def make_bookmark(id: str) -> Bookmark:
    return Bookmark(
        id=id,
        author="pasta_physicist",
        text=f"Pasta fact number {id}",
        url=f"https://x.com/pasta_physicist/status/{id}",
    )


def make_tags(category: str) -> BookmarkTags:
    return BookmarkTags(category=category, tags=["pasta"], city=None, summary="A pasta fact")


def test_tagged_bookmarks_are_not_tagged_again(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2")])

    save_tags(conn, "1", make_tags("Cooking"))

    still_untagged = untagged_bookmarks(conn)
    assert [b.id for b in still_untagged] == ["2"]


def test_piles_are_counted_biggest_first(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2"), make_bookmark("3")])

    save_tags(conn, "1", make_tags("Travel"))
    save_tags(conn, "2", make_tags("Cooking"))
    save_tags(conn, "3", make_tags("Cooking"))

    assert category_counts(conn) == {"Cooking": 2, "Travel": 1}
    assert existing_categories(conn) == ["Cooking", "Travel"]

def make_tags(category: str) -> BookmarkTags:
    return BookmarkTags(
        category=category, tags=["pasta"], city=None, summary="A pasta fact", has_deadline=False
    )
