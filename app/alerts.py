import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from dotenv import load_dotenv

load_dotenv()

SLACK_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_CHANNEL = os.getenv("SLACK_CHANNEL", "#twitter-alerts")
SPIKE_THRESHOLD = 5.0  # +500%


def check_and_alert():
    if not SLACK_TOKEN:
        return

    from scraper import get_db

    conn = get_db()
    cur = conn.cursor()
    # Compare last hour vs previous hour per hashtag
    cur.execute("""
        WITH last_hour AS (
            SELECT hashtag, SUM(tweet_count) AS cnt
            FROM trends
            WHERE fetched_at >= NOW() - INTERVAL '1 hour'
            GROUP BY hashtag
        ),
        prev_hour AS (
            SELECT hashtag, SUM(tweet_count) AS cnt
            FROM trends
            WHERE fetched_at >= NOW() - INTERVAL '2 hours'
              AND fetched_at < NOW() - INTERVAL '1 hour'
            GROUP BY hashtag
        )
        SELECT l.hashtag, l.cnt, p.cnt
        FROM last_hour l
        JOIN prev_hour p ON l.hashtag = p.hashtag
        WHERE p.cnt > 0 AND (l.cnt::float / p.cnt) >= %s
    """, (1 + SPIKE_THRESHOLD,))
    spikes = cur.fetchall()
    cur.close()
    conn.close()

    if not spikes:
        return

    client = WebClient(token=SLACK_TOKEN)
    for hashtag, current, previous in spikes:
        pct = round((current / previous - 1) * 100)
        try:
            client.chat_postMessage(
                channel=SLACK_CHANNEL,
                text=(
                    f":fire: *Spike detected!* `{hashtag}` gained *+{pct}%* tweets in the last hour "
                    f"({previous} → {current} tweets)."
                ),
            )
        except SlackApiError:
            pass
