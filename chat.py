import sqlite3
import sys

from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver

from pygmy_owl.agent import build_agent, final_text

DB_PATH = "data/owl.db"
CHATS_PATH = "data/chats.db"
# Claude Opus 5.5 prices, in dollars per million tokens
PRICE_INPUT = 4.00
PRICE_CACHE_WRITE = 5.00
PRICE_CACHE_READ = 0.20
PRICE_OUTPUT = 20.00


def chat_cost(values: dict) -> float:
    return (
        values.get("input_tokens", 0) * PRICE_INPUT
        + values.get("cache_write_tokens", 0) * PRICE_CACHE_WRITE
        + values.get("cache_read_tokens", 0) * PRICE_CACHE_READ
        + values.get("output_tokens", 0) * PRICE_OUTPUT
    ) / 1_000_000


def show_tool_calls(message: dict) -> None:
    if message["role"] != "assistant":
        return
    for block in message["content"]:
        if block["type"] == "tool_use":
            print(f"  🦉 checking {block['name']} {block['input']}")


if __name__ == "__main__":
    load_dotenv()
    chat_name = sys.argv[1] if len(sys.argv) > 1 else "main"
    config = {"configurable": {"thread_id": chat_name}}

    checkpointer = SqliteSaver(sqlite3.connect(CHATS_PATH, check_same_thread=False))
    agent = build_agent(checkpointer)

    earlier = agent.get_state(config).values.get("messages", [])
    print(f"Hoo! Chat '{chat_name}' ({len(earlier)} earlier messages). Type 'quit' to leave.")

    while True:
        try:
            question = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue

        cost_before = chat_cost(agent.get_state(config).values)
        inputs = {"db_path": DB_PATH, "messages": [{"role": "user", "content": question}]}
        for state in agent.stream(inputs, config, stream_mode="values"):
            show_tool_calls(state["messages"][-1])

        cost_after = chat_cost(state)
        print(f"\nowl> {final_text(state)}")
        print(
            f"  (this answer: ${cost_after - cost_before:.3f}"
            f" | whole chat: ${cost_after:.3f}"
            f" | {state.get('cache_read_tokens', 0)} tokens read from cache so far)"
        )

    print("\nHoo. The owl returns to its tree. It will remember.")
