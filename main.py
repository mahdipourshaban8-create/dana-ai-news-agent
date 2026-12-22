import os
import sys

import requests
from dotenv import load_dotenv

from collector import fetch_feeds
from database import init_db
from publisher import publish_pending

load_dotenv()

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:1235/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-vl-3b-instruct").strip()


def is_llm_ready() -> bool:
    url = f"{LLM_BASE_URL}/models"
    headers = {"Authorization": f"Bearer {LLM_API_KEY}"}
    try:
        with requests.Session() as session:
            if "127.0.0.1" in LLM_BASE_URL or "localhost" in LLM_BASE_URL:
                session.trust_env = False
            response = session.get(url, headers=headers, timeout=5)
            response.raise_for_status()
            models = response.json().get("data", [])
    except Exception as exc:
        print(f"LM Studio server is not reachable at {LLM_BASE_URL}: {exc}")
        return False

    if not models:
        print("LM Studio server is running, but no models are available.")
        return False

    available_ids = [item.get("id", "") for item in models]
    if LLM_MODEL and LLM_MODEL not in available_ids:
        print(f"Warning: model '{LLM_MODEL}' not found in server list: {available_ids}")
        return False

    return True


def run_pipeline(limit_per_feed: int = 5, publish_limit: int = 1) -> None:
    init_db()

    print("Step 1/3: Fetching RSS feeds...")
    new_count = fetch_feeds(limit_per_feed=limit_per_feed)
    print(f"New articles saved to DB: {new_count}\n")

    print("Step 2/3: Checking local LLM server...")
    if not is_llm_ready():
        print(
            "New articles are safely saved as pending. "
            "Start the LM Studio server and run main.py again."
        )
        return
    print(f"LLM server ready ({LLM_MODEL}).\n")

    print(
        f"Step 3/3: Analyzing and publishing up to {publish_limit} pending article(s)..."
    )
    sent_count = publish_pending(limit=publish_limit)
    print(f"\nDone. Collected={new_count}, Processed={sent_count}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    run_pipeline(limit_per_feed=5, publish_limit=1)
