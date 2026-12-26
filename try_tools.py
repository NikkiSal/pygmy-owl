from anthropic import Anthropic
from dotenv import load_dotenv

from pygmy_owl.tagger import MODEL
from pygmy_owl.tools import TOOLS, run_tool

DB_PATH = "data/owl.db"

load_dotenv()
client = Anthropic()

question = "Which places did I save in New York?"
response = client.beta.messages.create(
    model=MODEL,
    max_tokens=4000,
    tools=TOOLS,
    messages=[{"role": "user", "content": question}],
    betas=["server-side-fallback-2026-07-01"],
    fallbacks="default",
)

print("stop_reason:", response.stop_reason)
for block in response.content:
    print("\nblock type:", block.type)
    if block.type == "text":
        print("  text:", block.text)
    elif block.type == "tool_use":
        print("  Claude wants to call:", block.name)
        print("  with input:", block.input)
        print("  our tool returns:", run_tool(DB_PATH, block.name, block.input))
