from pygmy_owl.graph import build_graph

if __name__ == "__main__":
    graph = build_graph()
    result = graph.invoke({"path": "data/sample_bookmarks.json"})
    print(result["report"])
