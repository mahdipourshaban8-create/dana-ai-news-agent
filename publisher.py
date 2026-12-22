import html
import os
import sys
import time

import requests
from dotenv import load_dotenv

from ai_engine import analyze_article
from database import get_pending_articles, init_db, mark_failed, mark_published

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() == "true"
TELEGRAM_PROXY = os.getenv("TELEGRAM_PROXY", "").strip()


def format_post(article: dict, ai_data: dict) -> str:
    title = html.escape(ai_data["fa_title"])
    summary = html.escape(ai_data["fa_summary"])
    category = html.escape(ai_data.get("category") or "مدل‌های هوش مصنوعی")
    source = html.escape(article.get("source", ""))
    url = html.escape(article.get("url", ""), quote=True)

    return (
        f"🚀 <b>{title}</b>\n\n"
        f"{summary}\n\n"
        f"🏷 دسته‌بندی: {category}\n"
        f"🔹 منبع: {source}\n"
        f'🌐 <a href="{url}">لینک خبر اصلی</a>'
    )


def get_ai_content(article: dict) -> dict | None:
    if article.get("fa_title") and article.get("fa_summary"):
        return {
            "fa_title": article["fa_title"],
            "category": article.get("category") or "مدل‌های هوش مصنوعی",
            "fa_summary": article["fa_summary"],
        }

    raw_title = (article.get("title") or "").strip()
    raw_summary = (article.get("summary") or "").strip()[:1200]
    if not raw_title:
        return None

    return analyze_article(raw_title, raw_summary)


def send_to_telegram(text: str) -> bool:
    if DRY_RUN:
        print("\n--- [DRY RUN] Preview ---")
        print(text)
        print("-------------------------\n")
        return True

    if not BOT_TOKEN or not CHANNEL_ID:
        print("Error: TELEGRAM_BOT_TOKEN or TELEGRAM_CHANNEL_ID is missing in .env")
        return False

    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML",
    }
    proxies = {"http": TELEGRAM_PROXY, "https": TELEGRAM_PROXY} if TELEGRAM_PROXY else None

    try:
        response = requests.post(api_url, json=payload, proxies=proxies, timeout=20)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok"):
            print(f"Telegram API error: {data}")
            return False
        return True
    except Exception as exc:
        print(f"Error sending message: {exc}")
        return False


def publish_pending(limit: int = 2) -> int:
    articles = get_pending_articles(limit=limit)
    if not articles:
        print("No pending articles to publish.")
        return 0

    sent_count = 0
    for article in articles:
        print(f"Analyzing: {article.get('title', '')}")
        ai_data = get_ai_content(article)
        if not ai_data:
            print(f"Skipped (AI failed, kept pending): {article.get('title', '')}")
            continue

        post_text = format_post(article, ai_data)
        ok = send_to_telegram(post_text)

        if DRY_RUN:
            sent_count += 1
            continue

        if ok:
            mark_published(article["id"])
            sent_count += 1
            print(f"Published: {article['title']}")
            time.sleep(1.5)
        else:
            mark_failed(article["id"])
            print(f"Failed: {article['title']}")

    return sent_count


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    init_db()
    count = publish_pending(limit=1)
    print(f"Done. Processed {count} article(s). (DRY_RUN={DRY_RUN})")
