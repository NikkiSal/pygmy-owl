from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic

from pygmy_owl.agent import SYSTEM
from pygmy_owl.tagger import MODEL
from pygmy_owl.tools import run_tool

DB_PATH = "data/owl.db"


def search_bookmarks(query: str, limit: int = 5) -> str:
    """Search the user's saved bookmarks by meaning. Returns matches best first, each with a
    similarity score (below about 0.5 is usually unrelated), its pile, a summary and the link."""
    return run_tool(DB_PATH, "search_bookmarks", {"query": query, "limit": limit})


def list_piles() -> str:
    """List the user's bookmark piles (categories) and how many bookmarks each holds."""
    return run_tool(DB_PATH, "list_piles", {})


def upcoming_deadlines() -> str:
    """List deadlines found in the user's bookmarks that are today or later, soonest first."""
    return run_tool(DB_PATH, "upcoming_deadlines", {})


load_dotenv()
agent = create_agent(
    ChatAnthropic(model=MODEL, max_tokens=4000),
    tools=[search_bookmarks, list_piles, upcoming_deadlines],
    system_prompt=SYSTEM,
)

result = agent.invoke(
    {"messages": [{"role": "user", "content": "Which places did I save in New York?"}]}
)
for message in result["messages"]:
    message.pretty_print()
