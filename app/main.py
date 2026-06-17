import os
import psycopg2
from flask import Flask, jsonify, render_template
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv

from scraper import init_db, run_scrape, get_db
from analyzer import analyze_hashtag, save_sentiment
from alerts import check_and_alert

load_dotenv()

app = Flask(__name__)


def hourly_job():
    run_scrape()
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT hashtag FROM trends ORDER BY fetched_at DESC LIMIT 10")
    hashtags = [row[0] for row in cur.fetchall()]
    cur.close()
    conn.close()
    for h in hashtags:
        result = analyze_hashtag(h)
        save_sentiment(result)
    check_and_alert()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/trends")
def api_trends():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT hashtag, tweet_count, fetched_at
        FROM trends
        WHERE fetched_at >= NOW() - INTERVAL '24 hours'
        ORDER BY fetched_at DESC
        LIMIT 100
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([
        {"hashtag": r[0], "tweet_count": r[1], "fetched_at": r[2].isoformat()}
        for r in rows
    ])


@app.route("/api/sentiment")
def api_sentiment():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT ON (hashtag) hashtag, sentiment, compound, tweet_count, analyzed_at
        FROM sentiment
        ORDER BY hashtag, analyzed_at DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([
        {"hashtag": r[0], "sentiment": r[1], "compound": r[2],
         "tweet_count": r[3], "analyzed_at": r[4].isoformat()}
        for r in rows
    ])


@app.route("/api/history/<hashtag>")
def api_history(hashtag):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT tweet_count, fetched_at FROM trends
        WHERE hashtag = %s AND fetched_at >= NOW() - INTERVAL '24 hours'
        ORDER BY fetched_at ASC
    """, (hashtag,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([
        {"tweet_count": r[0], "fetched_at": r[1].isoformat()}
        for r in rows
    ])


if __name__ == "__main__":
    init_db()

    scheduler = BackgroundScheduler()
    scheduler.add_job(hourly_job, "interval", hours=1, id="hourly_scrape")
    scheduler.start()

    hourly_job()

    app.run(host="0.0.0.0", port=5000, debug=False)
