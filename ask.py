import sys

from dotenv import load_dotenv

from pygmy_owl.agent import build_agent, final_text

DB_PATH = "data/owl.db"

if __name__ == "__main__":
    load_dotenv()
    if len(sys.argv) < 2:
        print('Usage: uv run ask.py "your question"')
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    agent = build_agent()
    result = agent.invoke(
        {"db_path": DB_PATH, "messages": [{"role": "user", "content": question}]}
    )

    for message in result["messages"]:
        if message["role"] == "assistant":
            for block in message["content"]:
                if block["type"] == "tool_use":
                    print(f"  (owl used {block['name']} with {block['input']})")

    print()
    print(final_text(result))
