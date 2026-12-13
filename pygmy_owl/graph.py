"""The owl's brain: load bookmarks, then judge the stash."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from pygmy_owl.importer import load_bookmarks_file
from pygmy_owl.models import Bookmark


class OwlState(TypedDict):
    path: str
    bookmarks: list[Bookmark]
    problems: list[str]
    report: str


def load_bookmarks(state: OwlState) -> dict:
    bookmarks, problems = load_bookmarks_file(state["path"])
    return {"bookmarks": bookmarks, "problems": problems}


def judge_stash(state: OwlState) -> dict:
    bookmarks = state["bookmarks"]
    count = len(bookmarks)
    authors = {b.author for b in bookmarks}

    report = f"Hoo! You have {count} bookmarks from {len(authors)} different people."
    if count > 3:
        report += " You will read none of them. The owl has seen this before."
    else:
        report += " Suspiciously restrained. Are you feeling okay?"

    if state["problems"]:
        report += f"\nThe owl refused {len(state['problems'])} sketchy bookmark(s):"
        for problem in state["problems"]:
            report += f"\n  - {problem}"

    return {"report": report}


def build_graph():
    builder = StateGraph(OwlState)

    builder.add_node("load_bookmarks", load_bookmarks)
    builder.add_node("judge_stash", judge_stash)

    builder.add_edge(START, "load_bookmarks")
    builder.add_edge("load_bookmarks", "judge_stash")
    builder.add_edge("judge_stash", END)

    return builder.compile()
