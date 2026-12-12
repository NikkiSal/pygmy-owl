"""Step 1: the owl wakes up, counts your bookmarks, and judges you a little."""

import json
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class OwlState(TypedDict):
    path: str
    bookmarks: list[dict]
    report: str


def load_bookmarks(state: OwlState) -> dict:
    raw_text = Path(state["path"]).read_text(encoding="utf-8")
    bookmarks = json.loads(raw_text)
    return {"bookmarks": bookmarks}


def judge_stash(state: OwlState) -> dict:
    bookmarks = state["bookmarks"]
    count = len(bookmarks)
    authors = {b["author"] for b in bookmarks}

    report = f"Hoo! You have {count} bookmarks from {len(authors)} different people."
    if count > 3:
        report += " You will read none of them. The owl has seen this before."
    else:
        report += " Suspiciously restrained. Are you feeling okay?"

    return {"report": report}


def build_graph():
    builder = StateGraph(OwlState)

    builder.add_node("load_bookmarks", load_bookmarks)
    builder.add_node("judge_stash", judge_stash)

    builder.add_edge(START, "load_bookmarks")
    builder.add_edge("load_bookmarks", "judge_stash")
    builder.add_edge("judge_stash", END)

    return builder.compile()
