"""Claude reads a bookmark and sorts it into the right pile."""

from anthropic import Anthropic
from pydantic import BaseModel, Field

from pygmy_owl.models import Bookmark

MODEL = "claude-opus-5-5"

INSTRUCTIONS = """You organize someone's saved social media posts.
Read the bookmark and describe it so it can be found again later.

Categories are broad piles, like a shelf label. Keep the number of piles small:
if one of the existing categories fits, use it exactly as written.
Only create a new category when none of them fit, and keep it short, in Title Case.

Only fill in city if the post is clearly about a specific city.
Set has_deadline to true only if the post mentions a date or time limit
the reader could act on (applications, submissions, sign-ups, tickets, sales)."""


class BookmarkTags(BaseModel):
    category: str = Field(description="An existing category if one fits, otherwise a short new one")
    tags: list[str] = Field(description="2 to 4 short lowercase tags")
    city: str | None = Field(description="Just the city, e.g. 'New York' or 'Paris', or null")
    summary: str = Field(description="One short sentence saying what this bookmark is")
    has_deadline: bool = Field(description="True if the post mentions a deadline to act on")

def tag_bookmark(
    client: Anthropic, bookmark: Bookmark, existing_categories: list[str]
) -> BookmarkTags | None:
    categories_text = ", ".join(existing_categories) if existing_categories else "(none yet)"

    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=2000,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=INSTRUCTIONS,
        messages=[
            {
                "role": "user",
                "content": f"Existing categories: {categories_text}\n\n"
                f"Author: @{bookmark.author}\nPost: {bookmark.text}",
            }
        ],
        output_format=BookmarkTags,
    )

    if response.stop_reason == "refusal":
        return None
    return response.parsed_output
