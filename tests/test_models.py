
import pytest

from pydantic import ValidationError

from pygmy_owl.models import Bookmark


def make_bookmark(**changes):
    data = {
        "id": "1",
        "author": "pasta_physicist",
        "text": "Salt your pasta water",
        "url": "https://x.com/pasta_physicist/status/1",
    }
    data.update(changes)
    return Bookmark(**data)


def test_valid_bookmark_is_accepted():
    bookmark = make_bookmark()
    assert bookmark.author == "pasta_physicist"
    assert bookmark.source == "x"


def test_at_sign_is_removed_from_author():
    bookmark = make_bookmark(author="@pasta_physicist")
    assert bookmark.author == "pasta_physicist"


def test_bad_url_is_rejected():
    with pytest.raises(ValidationError):
        make_bookmark(url="lol no")


def test_created_at_becomes_a_real_date():
    bookmark = make_bookmark(created_at="2026-12-08T14:00:00Z")
    assert bookmark.created_at.year == 2026
