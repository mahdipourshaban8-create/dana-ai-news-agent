
import hashlib
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

DB_PATH = Path("data/news_agent.db")


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                unique_hash TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                url TEXT NOT NULL,
                source TEXT,
                published_at TEXT,
                status TEXT DEFAULT 'new',
                retry_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def make_hash(url: str) -> str:
    parts = urlsplit(url.strip())
    normalized = urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, "")
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def save_article(title: str, summary: str, url: str, source: str, published_at: str = "") -> bool:
    unique_hash = make_hash(url)
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO articles (unique_hash, title, summary, url, source, published_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (unique_hash, title, summary, url, source, published_at),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_pending_articles(limit: int = 5):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM articles
            WHERE status IN ('new', 'failed') AND retry_count < 3
            ORDER BY id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def mark_published(article_id: int):
    with get_connection() as conn:
        conn.execute("UPDATE articles SET status = 'published' WHERE id = ?", (article_id,))


def mark_failed(article_id: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE articles SET status = 'failed', retry_count = retry_count + 1 WHERE id = ?",
            (article_id,),
        )


if __name__ == "__main__":
    init_db()
    test_url = "https://example.com/ai-news-1/"
    first = save_article("Test AI News", "Sample summary", test_url, "TestSource")
    second = save_article("Test AI News", "Sample summary", "https://example.com/ai-news-1", "TestSource")
    print("First insert:", first)
    print("Duplicate insert:", second)
    print("Pending count:", len(get_pending_articles()))

    with get_connection() as conn:
        conn.execute("DELETE FROM articles WHERE unique_hash = ?", (make_hash(test_url),))
