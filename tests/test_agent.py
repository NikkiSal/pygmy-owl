import json
from types import SimpleNamespace

import pygmy_owl.agent as agent_module
from pygmy_owl.agent import build_agent, final_text
from pygmy_owl.models import Bookmark
from pygmy_owl.store import open_store, save_bookmarks, save_tags
from pygmy_owl.tagger import BookmarkTags
from pygmy_owl.tools import run_tool


class FakeBlock(SimpleNamespace):
    """Pretends to be a content block from the Anthropic SDK."""

    def to_dict(self, mode="python"):
        return dict(vars(self))


def fake_reply(stop_reason, *blocks):
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=list(blocks),
        usage=SimpleNamespace(
            input_tokens=100, output_tokens=10, cache_read_input_tokens=None, cache_creation_input_tokens=None
        ),
    )


class FakeClaude:
    """Pretends to be Anthropic(): hands out prepared replies in order."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.sent.append(list(kwargs["messages"]))
        return self.replies.pop(0)


def test_agent_runs_a_tool_then_answers(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    conn = open_store(db_path)
    save_bookmarks(
        conn,
        [Bookmark(id="1", author="nyc_eats_bot", text="Great slice", url="https://x.com/nyc_eats_bot/status/1")],
    )
    save_tags(
        conn,
        "1",
        BookmarkTags(category="Restaurants", tags=["pizza"], city="New York", summary="Pizza", has_deadline=False),
    )
    conn.close()

    tool_request = FakeBlock(type="tool_use", id="toolu_1", name="list_piles", input={})
    answer = FakeBlock(type="text", text="You have one pile: Restaurants.")
    fake = FakeClaude([fake_reply("tool_use", tool_request), fake_reply("end_turn", answer)])
    monkeypatch.setattr(agent_module, "Anthropic", lambda: fake)

    result = build_agent().invoke(
        {"db_path": db_path, "messages": [{"role": "user", "content": "what piles do I have?"}]}
    )

    assert final_text(result) == "You have one pile: Restaurants."
    assert len(fake.sent) == 2
    tool_result = fake.sent[1][-1]["content"][0]
    assert tool_result["tool_use_id"] == "toolu_1"
    assert json.loads(tool_result["content"]) == {"Restaurants": 1}
    assert result["input_tokens"] == 200


def test_unknown_tool_returns_an_error_instead_of_crashing(tmp_path):
    result = run_tool(str(tmp_path / "test.db"), "summon_dragon", {})
    assert json.loads(result) == {"error": "Unknown tool: summon_dragon"}
