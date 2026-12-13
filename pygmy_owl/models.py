"""What a bookmark IS, according to the owl."""

from datetime import datetime

from pydantic import BaseModel, HttpUrl, field_validator


class Bookmark(BaseModel):
    id: str
    author: str
    text: str
    url: HttpUrl
    created_at: datetime | None = None
    source: str = "x"

    @field_validator("author")
    @classmethod
    def strip_at_sign(cls, value: str) -> str:
        return value.lstrip("@")
