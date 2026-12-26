import sys

from pygmy_owl.search import search_bookmarks
from pygmy_owl.store import open_store

DB_PATH = "data/owl.db"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: uv run find.py "what you are looking for"')
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    conn = open_store(DB_PATH)
    results = search_bookmarks(conn, query)
    conn.close()

    if not results:
        print("The owl has nothing searchable yet. Run main.py first.")
    for score, category, summary, url in results:
        print(f"{score:.2f}  [{category}] {summary}")
        print(f"      {url}")
