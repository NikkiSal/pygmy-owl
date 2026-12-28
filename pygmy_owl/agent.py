"""The owl's chat brain: Claude picks tools, we run them, repeat until Claude answers."""

import operator
from typing import Annotated, TypedDict

from anthropic import Anthropic
from langgraph.graph import END, START, StateGraph

from pygmy_owl.tagger import MODEL
from pygmy_owl.tools import TOOLS, run_tool

SYSTEM = """You are PygmyOwl, a small, slightly smug owl who helps the user find things \
in their own saved bookmarks.

- Use the tools to look things up. Never invent a bookmark.
- Leave out search results that are clearly unrelated to the question.
- Include the link for every bookmark you mention.
- Keep answers short. A little owl humor is welcome."""


class ChatState(TypedDict):
    db_path: str
    messages: Annotated[list, operator.add]
    stop_reason: str
    input_tokens: Annotated[int, operator.add]
    output_tokens: Annotated[int, operator.add]
    cache_read_tokens: Annotated[int, operator.add]
    cache_write_tokens: Annotated[int, operator.add]


def call_claude(state: ChatState) -> dict:
    response = Anthropic().beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM,
        tools=TOOLS,
        messages=state["messages"],
        cache_control={"type": "ephemeral"},
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    content = [block.to_dict(mode="json") for block in response.content]
    return {
        "messages": [{"role": "assistant", "content": content}],
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "cache_read_tokens": response.usage.cache_read_input_tokens or 0,
        "cache_write_tokens": response.usage.cache_creation_input_tokens or 0,
    }


def run_tools(state: ChatState) -> dict:
    last_message = state["messages"][-1]
    results = []
    for block in last_message["content"]:
        if block["type"] == "tool_use":
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block["id"],
                    "content": run_tool(state["db_path"], block["name"], block["input"]),
                }
            )
    return {"messages": [{"role": "user", "content": results}]}


def route_after_claude(state: ChatState) -> str:
    if state["stop_reason"] == "tool_use":
        return "run_tools"
    return END


def final_text(state: ChatState) -> str:
    if state["stop_reason"] == "refusal":
        return "Hoo. The owl can't help with that one."
    last_message = state["messages"][-1]
    return "".join(block["text"] for block in last_message["content"] if block["type"] == "text")


def build_agent(checkpointer=None):
    builder = StateGraph(ChatState)

    builder.add_node("call_claude", call_claude)
    builder.add_node("run_tools", run_tools)

    builder.add_edge(START, "call_claude")
    builder.add_conditional_edges("call_claude", route_after_claude, ["run_tools", END])
    builder.add_edge("run_tools", "call_claude")

    return builder.compile(checkpointer=checkpointer)
