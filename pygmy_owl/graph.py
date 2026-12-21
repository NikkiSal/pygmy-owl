"""The owl's brain: load, stash, tag, check for deadlines, make searchable, then judge."""

from datetime import date
from typing import TypedDict

from anthropic import Anthropic
from langgraph.graph import END, START, StateGraph

from pygmy_owl.deadlines import find_deadline
from pygmy_owl.embedder import MODEL_NAME, embed_bookmarks
from pygmy_owl.importer import load_bookmarks_file
from pygmy_owl.models import Bookmark
from pygmy_owl.store import (
    bookmarks_needing_deadline,
    bookmarks_needing_embedding,
    category_counts,
    count_bookmarks,
    existing_categories,
    open_store,
    save_bookmarks,
    save_deadline,
    save_embedding,
    save_tags,
    untagged_bookmarks,
    upcoming_deadlines,
)
from pygmy_owl.tagger import tag_bookmark


class OwlState(TypedDict):
    path: str
    db_path: str
    bookmarks: list[Bookmark]
    problems: list[str]
    new_count: int
    total_count: int
    tagged_count: int
    piles: dict[str, int]
    deadline_candidates: int
    upcoming: list[tuple[str, str, str]]
    embedded_count: int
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


def tag_new_bookmarks(state: OwlState) -> dict:
    conn = open_store(state["db_path"])
    client = Anthropic()
    piles = existing_categories(conn)
    tagged = 0

    for bookmark in untagged_bookmarks(conn):
        tags = tag_bookmark(client, bookmark, piles)
        if tags is None:
            continue
        save_tags(conn, bookmark.id, tags)
        if tags.category not in piles:
            piles.append(tags.category)
        tagged += 1

    counts = category_counts(conn)
    candidates = len(bookmarks_needing_deadline(conn))
    conn.close()
    return {"tagged_count": tagged, "piles": counts, "deadline_candidates": candidates}


def route_after_tagging(state: OwlState) -> str:
    if state["deadline_candidates"] > 0:
        return "find_deadlines"
    return "check_radar"


def find_deadlines(state: OwlState) -> dict:
    conn = open_store(state["db_path"])
    client = Anthropic()

    for bookmark in bookmarks_needing_deadline(conn):
        deadline = find_deadline(client, bookmark)
        if deadline is not None:
            save_deadline(conn, bookmark.id, deadline)

    conn.close()
    return {}


def check_radar(state: OwlState) -> dict:
    conn = open_store(state["db_path"])
    upcoming = upcoming_deadlines(conn, date.today())
    conn.close()
    return {"upcoming": upcoming}


def embed_new_bookmarks(state: OwlState) -> dict:
    conn = open_store(state["db_path"])
    waiting = bookmarks_needing_embedding(conn, MODEL_NAME)
    ids = [bookmark_id for bookmark_id, _ in waiting]
    texts = [text for _, text in waiting]

    vectors = embed_bookmarks(texts)
    for bookmark_id, vector in zip(ids, vectors):
        save_embedding(conn, bookmark_id, MODEL_NAME, vector)

    conn.close()
    return {"embedded_count": len(vectors)}


def judge_stash(state: OwlState) -> dict:
    total = state["total_count"]
    new = state["new_count"]

    report = f"Hoo! {new} new bookmark(s) stashed. The tree hole now holds {total}."
    if new == 0:
        report += " Nothing new. You bookmarked the same things twice, didn't you?"
    elif total > 3:
        report += " You will read none of them. The owl has seen this before."

    report += f"\nThe owl sorted {state['tagged_count']} bookmark(s). Your piles:"
    for category, count in state["piles"].items():
        report += f"\n  {category}: {count}"

    if state["upcoming"]:
        report += "\n⏰ Deadlines coming up:"
        for due_date, what, url in state["upcoming"]:
            report += f"\n  {due_date}  {what}  ({url})"
    else:
        report += "\n⏰ No deadlines coming up. Suspicious, but okay."

    report += f"\n🔎 {state['embedded_count']} bookmark(s) made searchable by meaning."

    if state["problems"]:
        report += f"\nThe owl refused {len(state['problems'])} sketchy bookmark(s):"
        for problem in state["problems"]:
            report += f"\n  - {problem}"

    return {"report": report}


def build_graph():
    builder = StateGraph(OwlState)

    builder.add_node("load_bookmarks", load_bookmarks)
    builder.add_node("stash_bookmarks", stash_bookmarks)
    builder.add_node("tag_new_bookmarks", tag_new_bookmarks)
    builder.add_node("find_deadlines", find_deadlines)
    builder.add_node("check_radar", check_radar)
    builder.add_node("embed_new_bookmarks", embed_new_bookmarks)
    builder.add_node("judge_stash", judge_stash)

    builder.add_edge(START, "load_bookmarks")
    builder.add_edge("load_bookmarks", "stash_bookmarks")
    builder.add_edge("stash_bookmarks", "tag_new_bookmarks")
    builder.add_conditional_edges(
        "tag_new_bookmarks", route_after_tagging, ["find_deadlines", "check_radar"]
    )
    builder.add_edge("find_deadlines", "check_radar")
    builder.add_edge("check_radar", "embed_new_bookmarks")
    builder.add_edge("embed_new_bookmarks", "judge_stash")
    builder.add_edge("judge_stash", END)

    return builder.compile()
