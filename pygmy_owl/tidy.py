"""Tidies piles: Claude suggests merges and moves, you approve each one, then we apply them."""

import operator
from typing import Annotated, TypedDict

from anthropic import Anthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from pygmy_owl.embedder import MODEL_NAME, embed_bookmarks
from pygmy_owl.store import (
    bookmarks_needing_embedding,
    merge_piles,
    move_bookmark,
    open_store,
    piles_with_summaries,
    save_embedding,
)
from pygmy_owl.tagger import MODEL

INSTRUCTIONS = """You review how someone's saved bookmarks are sorted into piles and suggest \
a tidier arrangement. The piles were created automatically, one bookmark at a time, so \
they can drift.

Suggest only changes that clearly help:
- Merge two piles when they mean the same thing (e.g. "Coding" and "Programming"). \
Keep the clearer name.
- Move a bookmark when it clearly belongs somewhere else. You may move it to an \
existing pile or to a new pile with a short Title Case name.
- If everything already looks sensible, return empty lists. Fewer, confident \
suggestions beat many weak ones."""


class Merge(BaseModel):
    merge_away: str = Field(description="The pile to empty and remove, exactly as written")
    into: str = Field(description="The pile to keep, exactly as written")
    reason: str = Field(description="One short sentence explaining why")


class Move(BaseModel):
    bookmark_id: str = Field(description="The id of the bookmark to move, exactly as written")
    to_pile: str = Field(description="The pile it should go to (existing or new)")
    reason: str = Field(description="One short sentence explaining why")


class TidyPlan(BaseModel):
    merges: list[Merge]
    moves: list[Move]


def describe_piles(piles: dict[str, list[tuple[str, str]]]) -> str:
    lines = []
    for pile, bookmarks in piles.items():
        lines.append(f"Pile: {pile}")
        for bookmark_id, summary in bookmarks:
            lines.append(f"  [{bookmark_id}] {summary}")
    return "\n".join(lines)


def suggest_tidy(client: Anthropic, piles: dict[str, list[tuple[str, str]]]) -> TidyPlan | None:
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=INSTRUCTIONS,
        messages=[{"role": "user", "content": describe_piles(piles)}],
        output_format=TidyPlan,
    )

    if response.stop_reason == "refusal":
        return None
    return response.parsed_output


class TidyState(TypedDict):
    db_path: str
    pending: list[dict]
    log: Annotated[list[str], operator.add]


def suggest(state: TidyState) -> dict:
    conn = open_store(state["db_path"])
    piles = piles_with_summaries(conn)
    conn.close()

    plan = suggest_tidy(Anthropic(), piles)
    if plan is None:
        return {"pending": [], "log": ["The owl declined to tidy. Hoo."]}

    pending = [{"kind": "merge", **merge.model_dump()} for merge in plan.merges]
    pending += [{"kind": "move", **move.model_dump()} for move in plan.moves]
    if not pending:
        return {"pending": [], "log": ["Your piles look tidy already. The owl is almost impressed."]}
    return {"pending": pending}


def describe_change(change: dict) -> str:
    if change["kind"] == "merge":
        return f"Merge pile '{change['merge_away']}' into '{change['into']}'? ({change['reason']})"
    return f"Move bookmark {change['bookmark_id']} to '{change['to_pile']}'? ({change['reason']})"


def review_next(state: TidyState) -> dict:
    change = state["pending"][0]
    answer = interrupt(describe_change(change)).strip()

    conn = open_store(state["db_path"])
    if answer.lower() in ("y", "yes"):
        if change["kind"] == "merge":
            count = merge_piles(conn, change["merge_away"], change["into"])
            line = f"Merged '{change['merge_away']}' into '{change['into']}' ({count} bookmarks)."
        else:
            count = move_bookmark(conn, change["bookmark_id"], change["to_pile"])
            line = f"Moved bookmark {change['bookmark_id']} to '{change['to_pile']}'."
        if count == 0:
            line = f"Skipped: nothing matched ({describe_change(change)})"
    elif change["kind"] == "move" and answer and answer.lower() not in ("n", "no"):
        move_bookmark(conn, change["bookmark_id"], answer)
        line = f"Moved bookmark {change['bookmark_id']} to '{answer}' (your choice)."
    else:
        line = f"Left alone: {describe_change(change)}"
    conn.close()

    return {"pending": state["pending"][1:], "log": [line]}


def re_embed(state: TidyState) -> dict:
    conn = open_store(state["db_path"])
    waiting = bookmarks_needing_embedding(conn, MODEL_NAME)
    vectors = embed_bookmarks([text for _, text in waiting])
    for (bookmark_id, _), vector in zip(waiting, vectors):
        save_embedding(conn, bookmark_id, MODEL_NAME, vector)
    conn.close()
    return {"log": [f"Re-embedded {len(vectors)} changed bookmark(s) for search."]}


def route_next(state: TidyState) -> str:
    if state["pending"]:
        return "review_next"
    return "re_embed"


def build_tidy_graph(checkpointer):
    builder = StateGraph(TidyState)

    builder.add_node("suggest", suggest)
    builder.add_node("review_next", review_next)
    builder.add_node("re_embed", re_embed)

    builder.add_edge(START, "suggest")
    builder.add_conditional_edges("suggest", route_next, ["review_next", "re_embed"])
    builder.add_conditional_edges("review_next", route_next, ["review_next", "re_embed"])
    builder.add_edge("re_embed", END)

    return builder.compile(checkpointer=checkpointer)
