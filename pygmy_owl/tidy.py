"""Suggests a tidier set of piles: merge piles that mean the same thing, move misfiled bookmarks."""

from anthropic import Anthropic
from pydantic import BaseModel, Field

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
