"""The deadline radar: Claude works out the real due date of a bookmark."""

from datetime import date

from anthropic import Anthropic
from pydantic import BaseModel, Field

from pygmy_owl.models import Bookmark
from pygmy_owl.tagger import MODEL

INSTRUCTIONS = """You find deadlines in saved social media posts.
Work out the exact calendar date of the deadline.
Relative dates like "Friday" or "in 3 days" are relative to when the post was written,
not to today. If a date has no year, pick the first one on or after the post date.
If there is no real deadline, or you can't tell the date, set due_date to null."""


class Deadline(BaseModel):
    due_date: date | None = Field(description="The deadline as YYYY-MM-DD, or null")
    what: str = Field(description="What must be done by then, in a few words")


def find_deadline(client: Anthropic, bookmark: Bookmark) -> Deadline | None:
    written = bookmark.created_at.date().isoformat() if bookmark.created_at else "unknown"

    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=INSTRUCTIONS,
        messages=[
            {
                "role": "user",
                "content": f"Post written on: {written}\n"
                f"Author: @{bookmark.author}\nPost: {bookmark.text}",
            }
        ],
        output_format=Deadline,
    )

    if response.stop_reason == "refusal":
        return None
    return response.parsed_output
