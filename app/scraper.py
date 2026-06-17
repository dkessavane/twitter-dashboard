import os
import requests
import psycopg2
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
]

DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/twitter_dashboard")


def get_db():
    return psycopg2.connect(DB_URL)


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS trends (
            id SERIAL PRIMARY KEY,
            hashtag TEXT NOT NULL,
            tweet_count INTEGER NOT NULL,
            fetched_at TIMESTAMP DEFAULT NOW()
        );
    """)
    conn.commit()
    cur.close()
    conn.close()


def fetch_trends():
    """Fetch trending hashtags from Nitter (no API key needed)."""
    for instance in NITTER_INSTANCES:
        try:
            resp = requests.get(f"{instance}/search/trending", timeout=10,
                                headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                return _parse_nitter_trends(resp.text, instance)
        except requests.RequestException:
            continue
    return []


def _parse_nitter_trends(html: str, base_url: str) -> list[dict]:
    """Extract hashtags from Nitter trending page HTML."""
    from html.parser import HTMLParser

    class TrendParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.trends = []
            self._in_trend = False

        def handle_starttag(self, tag, attrs):
            attrs_dict = dict(attrs)
            href = attrs_dict.get("href", "")
            if tag == "a" and "/search?q=%23" in href:
                self._in_trend = True

        def handle_data(self, data):
            data = data.strip()
            if self._in_trend and data.startswith("#"):
                self.trends.append({"hashtag": data, "tweet_count": 0})
                self._in_trend = False

    parser = TrendParser()
    parser.feed(html)
    return parser.trends[:20]


def save_trends(trends: list[dict]):
    if not trends:
        return
    conn = get_db()
    cur = conn.cursor()
    for t in trends:
        cur.execute(
            "INSERT INTO trends (hashtag, tweet_count, fetched_at) VALUES (%s, %s, %s)",
            (t["hashtag"], t.get("tweet_count", 0), datetime.utcnow()),
        )
    conn.commit()
    cur.close()
    conn.close()


def run_scrape():
    trends = fetch_trends()
    save_trends(trends)
    return trends
