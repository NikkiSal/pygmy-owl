from dotenv import load_dotenv

from pygmy_owl.agent import build_agent, final_text

DB_PATH = "data/owl.db"
DOLLARS_PER_INPUT_TOKEN = 4 / 1_000_000
DOLLARS_PER_OUTPUT_TOKEN = 20 / 1_000_000


def show_tool_calls(message: dict) -> None:
    if message["role"] != "assistant":
        return
    for block in message["content"]:
        if block.type == "tool_use":
            print(f"  🦉 checking {block.name} {block.input}")


if __name__ == "__main__":
    load_dotenv()
    agent = build_agent()
    messages = []
    print("Hoo! Ask me about your bookmarks. Type 'quit' to leave.")

    while True:
        try:
            question = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue

        messages.append({"role": "user", "content": question})
        inputs = {"db_path": DB_PATH, "messages": messages}

        for state in agent.stream(inputs, stream_mode="values"):
            show_tool_calls(state["messages"][-1])

        messages = state["messages"]
        cost = (
            state["input_tokens"] * DOLLARS_PER_INPUT_TOKEN
            + state["output_tokens"] * DOLLARS_PER_OUTPUT_TOKEN
        )
        print(f"\nowl> {final_text(state)}")
        print(f"  ({state['input_tokens']} in / {state['output_tokens']} out, about ${cost:.3f})")

    print("\nHoo. The owl returns to its tree.")
