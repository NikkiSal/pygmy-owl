"""The owl's brain: load bookmarks, stash them, then judge the stash."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from pygmy_owl.importer import load_bookmarks_file
from pygmy_owl.models import Bookmark
from pygmy_owl.store import count_bookmarks, open_store, save_bookmarks


class OwlState(TypedDict):
    path: str
    db_path: str
    bookmarks: list[Bookmark]
    problems: list[str]
    new_count: int
    total_count: int
    report: str


def load_bookmarks(state: OwlState) -> dict:
    bookmarks, problems = load_bookmarks_file(state["path"])
    return {"bookmarks": bookmarks, "problems": problems}


def stash_bookmarks(state: OwlState) -> dict:
    conn = open_store(state["db_path"])
    new_count = save_bookmarks(conn, state["bookmarks"])
    total_count = count_bookmarks(conn)
    conn.close()
    return {"new_count": new_count, "total_count": total_count}


def judge_stash(state: OwlState) -> dict:
    total = state["total_count"]
    new = state["new_count"]

    report = f"Hoo! {new} new bookmark(s) stashed. The tree hole now holds {total}."
    if new == 0:
        report += " Nothing new. You bookmarked the same things twice, didn't you?"
    elif total > 3:
        report += " You will read none of them. The owl has seen this before."

    if state["problems"]:
        report += f"\nThe owl refused {len(state['problems'])} sketchy bookmark(s):"
        for problem in state["problems"]:
            report += f"\n  - {problem}"

    return {"report": report}


def build_graph():
    builder = StateGraph(OwlState)

    builder.add_node("load_bookmarks", load_bookmarks)
    builder.add_node("stash_bookmarks", stash_bookmarks)
    builder.add_node("judge_stash", judge_stash)

    builder.add_edge(START, "load_bookmarks")
    builder.add_edge("load_bookmarks", "stash_bookmarks")
    builder.add_edge("stash_bookmarks", "judge_stash")
    builder.add_edge("judge_stash", END)

    return builder.compile()
