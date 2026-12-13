import sys

from pygmy_owl.graph import build_graph

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_bookmarks.json"
    graph = build_graph()
    result = graph.invoke({"path": path})
    print(result["report"])
