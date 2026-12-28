from anthropic import Anthropic
from dotenv import load_dotenv

from pygmy_owl.store import open_store, piles_with_summaries
from pygmy_owl.tidy import suggest_tidy

DB_PATH = "data/owl.db"

if __name__ == "__main__":
    load_dotenv()
    conn = open_store(DB_PATH)
    piles = piles_with_summaries(conn)
    conn.close()

    plan = suggest_tidy(Anthropic(), piles)
    if plan is None:
        print("The owl declined to tidy. Hoo.")
    elif not plan.merges and not plan.moves:
        print("Your piles look tidy already. The owl is almost impressed.")
    else:
        for merge in plan.merges:
            print(f"MERGE  '{merge.merge_away}' into '{merge.into}': {merge.reason}")
        for move in plan.moves:
            print(f"MOVE   bookmark {move.bookmark_id} to '{move.to_pile}': {move.reason}")
        print("\n(Nothing was changed. That's the next piece.)")
