import os
import requests
import psycopg2
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from dotenv import load_dotenv

load_dotenv()

DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/twitter_dashboard")
NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
]

_analyzer = SentimentIntensityAnalyzer()


def get_sentiment(text: str) -> dict:
    scores = _analyzer.polarity_scores(text)
    label = "positive" if scores["compound"] >= 0.05 else "negative" if scores["compound"] <= -0.05 else "neutral"
    return {"compound": scores["compound"], "label": label}


def fetch_tweets_for_hashtag(hashtag: str, limit: int = 20) -> list[str]:
    """Scrape recent tweets for a hashtag from Nitter."""
    from html.parser import HTMLParser

    class TweetParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.tweets = []
            self._in_content = False

        def handle_starttag(self, tag, attrs):
            attrs_dict = dict(attrs)
            if attrs_dict.get("class") == "tweet-content media-body":
                self._in_content = True

        def handle_data(self, data):
            if self._in_content and data.strip():
                self.tweets.append(data.strip())
                self._in_content = False

    tag = hashtag.lstrip("#")
    for instance in NITTER_INSTANCES:
        try:
            url = f"{instance}/search?q=%23{tag}"
            resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                parser = TweetParser()
                parser.feed(resp.text)
                return parser.tweets[:limit]
        except requests.RequestException:
            continue
    return []


def analyze_hashtag(hashtag: str) -> dict:
    tweets = fetch_tweets_for_hashtag(hashtag)
    if not tweets:
        return {"hashtag": hashtag, "sentiment": "neutral", "compound": 0.0, "tweet_count": 0}

    scores = [get_sentiment(t)["compound"] for t in tweets]
    avg = sum(scores) / len(scores)
    label = "positive" if avg >= 0.05 else "negative" if avg <= -0.05 else "neutral"
    return {
        "hashtag": hashtag,
        "sentiment": label,
        "compound": round(avg, 4),
        "tweet_count": len(tweets),
    }


def save_sentiment(result: dict):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sentiment (
            id SERIAL PRIMARY KEY,
            hashtag TEXT NOT NULL,
            sentiment TEXT NOT NULL,
            compound FLOAT NOT NULL,
            tweet_count INTEGER NOT NULL,
            analyzed_at TIMESTAMP DEFAULT NOW()
        );
    """)
    cur.execute(
        "INSERT INTO sentiment (hashtag, sentiment, compound, tweet_count) VALUES (%s, %s, %s, %s)",
        (result["hashtag"], result["sentiment"], result["compound"], result["tweet_count"]),
    )
    conn.commit()
    cur.close()
    conn.close()
