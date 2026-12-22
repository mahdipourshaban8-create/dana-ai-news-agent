import feedparser
import requests
from bs4 import BeautifulSoup

from database import get_pending_articles, init_db, save_article

RSS_FEEDS = {
    "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
    "Hugging Face Blog": "https://huggingface.co/blog/feed.xml",
    "MIT Tech Review AI": "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
}

HEADERS = {"User-Agent": "Mozilla/5.0 (DANA-AI-News-Agent/1.0)"}


def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    text = BeautifulSoup(raw_html, "html.parser").get_text(separator=" ", strip=True)
    return " ".join(text.split())[:600]


def fetch_feeds(limit_per_feed: int = 5) -> int:
    new_count = 0

    for source_name, feed_url in RSS_FEEDS.items():
        print(f"Checking: {source_name} ...")
        try:
            response = requests.get(feed_url, headers=HEADERS, timeout=15)
            response.raise_for_status()
            feed = feedparser.parse(response.content)
        except Exception as exc:
            print(f"  Error reading {source_name}: {exc}")
            continue

        added_here = 0
        for entry in feed.entries[:limit_per_feed]:
            title = clean_html(entry.get("title", ""))
            url = entry.get("link", "").strip()
            if not title or not url:
                continue

            raw_summary = entry.get("summary") or entry.get("description") or ""
            summary = clean_html(raw_summary)
            published_at = entry.get("published", "") or entry.get("updated", "")

            if save_article(title, summary, url, source_name, published_at):
                added_here += 1
                new_count += 1

        print(f"  Saved {added_here} new articles.")

    return new_count


if __name__ == "__main__":
    init_db()
    total_new = fetch_feeds(limit_per_feed=5)
    print(f"\nTotal new articles saved: {total_new}")

    pending = get_pending_articles(limit=3)
    print(f"Sample pending articles ({len(pending)}):")
    for item in pending:
        print(f"- [{item['source']}] {item['title']}")
