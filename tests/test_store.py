from pygmy_owl.models import Bookmark
from pygmy_owl.store import count_bookmarks, open_store, save_bookmarks


def make_bookmark(id: str) -> Bookmark:
    return Bookmark(
        id=id,
        author="pasta_physicist",
        text=f"Pasta fact number {id}",
        url=f"https://x.com/pasta_physicist/status/{id}",
    )


def test_saving_twice_does_not_duplicate(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    bookmarks = [make_bookmark("1"), make_bookmark("2")]

    assert save_bookmarks(conn, bookmarks) == 2
    assert save_bookmarks(conn, bookmarks) == 0
    assert count_bookmarks(conn) == 2


def test_only_new_bookmarks_are_counted(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1")])

    new = save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2")])

    assert new == 1
    assert count_bookmarks(conn) == 2
