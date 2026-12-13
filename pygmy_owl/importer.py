"""Reads a bookmark file and lets only valid bookmarks in."""

import json
from pathlib import Path

from pydantic import ValidationError

from pygmy_owl.models import Bookmark


def load_bookmarks_file(path: str) -> tuple[list[Bookmark], list[str]]:
    raw_items = json.loads(Path(path).read_text(encoding="utf-8"))

    bookmarks: list[Bookmark] = []
    problems: list[str] = []

    for position, item in enumerate(raw_items, start=1):
        try:
            bookmarks.append(Bookmark.model_validate(item))
        except ValidationError as error:
            bad_fields = ", ".join(str(e["loc"][0]) for e in error.errors())
            problems.append(f"Bookmark #{position} rejected (problem with: {bad_fields})")

    return bookmarks, problems
