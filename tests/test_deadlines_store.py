from datetime import date

from pygmy_owl.deadlines import Deadline
from pygmy_owl.models import Bookmark
from pygmy_owl.store import (
    bookmarks_needing_deadline,
    open_store,
    save_bookmarks,
    save_deadline,
    save_tags,
    upcoming_deadlines,
)
from pygmy_owl.tagger import BookmarkTags


def make_bookmark(id: str) -> Bookmark:
    return Bookmark(
        id=id,
        author="grant_goblin",
        text=f"Grant number {id}, apply soon!",
        url=f"https://x.com/grant_goblin/status/{id}",
    )


def make_tags(has_deadline: bool) -> BookmarkTags:
    return BookmarkTags(
        category="Career", tags=["grant"], city=None, summary="A grant", has_deadline=has_deadline
    )


def test_only_deadline_bookmarks_are_checked_once(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2")])
    save_tags(conn, "1", make_tags(has_deadline=True))
    save_tags(conn, "2", make_tags(has_deadline=False))

    assert [b.id for b in bookmarks_needing_deadline(conn)] == ["1"]

    save_deadline(conn, "1", Deadline(due_date=date(2027, 1, 9), what="Apply for the grant"))
    assert bookmarks_needing_deadline(conn) == []


def test_upcoming_skips_past_deadlines_and_sorts_soonest_first(tmp_path):
    conn = open_store(str(tmp_path / "test.db"))
    save_bookmarks(conn, [make_bookmark("1"), make_bookmark("2"), make_bookmark("3")])
    save_deadline(conn, "1", Deadline(due_date=date(2027, 1, 9), what="Grant"))
    save_deadline(conn, "2", Deadline(due_date=date(2026, 12, 1), what="Missed it"))
    save_deadline(conn, "3", Deadline(due_date=date(2026, 12, 18), what="Tickets"))

    upcoming = upcoming_deadlines(conn, today=date(2026, 12, 16))

    assert [what for _, what, _ in upcoming] == ["Tickets", "Grant"]
