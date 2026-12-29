import sys

from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from pygmy_owl.tidy import build_tidy_graph

DB_PATH = "data/owl.db"

if __name__ == "__main__":
    load_dotenv()
    approve_all = "--yes" in sys.argv

    graph = build_tidy_graph(InMemorySaver())
    config = {"configurable": {"thread_id": "tidy"}}

    print("Hoo. The owl is inspecting your piles...")
    result = graph.invoke({"db_path": DB_PATH}, config)

    while "__interrupt__" in result:
        question = result["__interrupt__"][0].value
        if approve_all:
            print(f"\n{question}\n  -> yes (--yes)")
            answer = "y"
        else:
            answer = input(f"\n{question}\n  y = yes, n = no, or type a different pile name: ")
        result = graph.invoke(Command(resume=answer), config)

    print()
    for line in result.get("log", []):
        print(line)
