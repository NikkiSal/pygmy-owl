import sys

from dotenv import load_dotenv


from pygmy_owl.graph import build_graph

DB_PATH = "data/owl.db"

if __name__ == "__main__":
    load_dotenv()
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_bookmarks.json"
    graph = build_graph()
    result = graph.invoke({"path": path, "db_path": DB_PATH})
    print(result["report"])
