"""Tools the chat agent can call: plain Python functions, plus descriptions Claude reads."""

import json
from datetime import date

from pygmy_owl.search import search_bookmarks
from pygmy_owl.store import category_counts, open_store, upcoming_deadlines

TOOLS = [
    {
        "name": "search_bookmarks",
        "description": (
            "Search the user's saved bookmarks by meaning. Use this for any question about "
            "what they saved. Returns matches best first, each with a similarity score "
            "(higher is closer; below about 0.5 is usually unrelated), its pile, a summary "
            "and the link."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to look for, in plain words, e.g. 'restaurants in New York'.",
                },
                "limit": {
                    "type": "integer",
                    "description": "How many results to return, 1 to 20. Default 5.",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_piles",
        "description": "List the user's bookmark piles (categories) and how many bookmarks each holds.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "upcoming_deadlines",
        "description": "List deadlines found in the user's bookmarks that are today or later, soonest first.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


def run_tool(db_path: str, name: str, tool_input: dict) -> str:
    conn = open_store(db_path)
    try:
        if name == "search_bookmarks":
            limit = max(1, min(int(tool_input.get("limit", 5)), 20))
            results = search_bookmarks(conn, tool_input["query"], limit)
            data = [
                {"score": round(score, 2), "pile": pile, "summary": summary, "url": url}
                for score, pile, summary, url in results
            ]
        elif name == "list_piles":
            data = category_counts(conn)
        elif name == "upcoming_deadlines":
            data = [
                {"due": due, "what": what, "url": url}
                for due, what, url in upcoming_deadlines(conn, date.today())
            ]
        else:
            data = {"error": f"Unknown tool: {name}"}
    finally:
        conn.close()
    return json.dumps(data)
