from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from analyzer import get_sentiment
from scraper import get_db, init_db


HASHTAG_PATTERN = re.compile(r"#([A-Za-z0-9_]+)")
TEXT_KEYS = ("text", "full_text", "tweet_text", "content", "body")
HASHTAG_KEYS = ("hashtags", "hashtag", "tags")


def _load_json_lines(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            value = json.loads(line)
            if isinstance(value, dict):
                records.append(value)
    return records


def _load_json(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        for key in ("data", "tweets", "items", "results"):
            rows = value.get(key)
            if isinstance(rows, list):
                return [row for row in rows if isinstance(row, dict)]
        return [value]
    return []


def load_export(path: str | Path) -> list[dict[str, Any]]:
    export_path = Path(path)
    suffix = export_path.suffix.lower()
    if suffix == ".csv":
        with export_path.open(newline="", encoding="utf-8-sig") as file:
            return [dict(row) for row in csv.DictReader(file)]
    if suffix in {".jsonl", ".ndjson"}:
        return _load_json_lines(export_path)
    return _load_json(export_path)


def _first_text(record: dict[str, Any]) -> str:
    for key in TEXT_KEYS:
        value = record.get(key)
        if value:
            return str(value)
    return ""


def _split_hashtag_value(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip().lstrip("#") for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip().lstrip("#") for item in re.split(r"[,\s]+", value) if item.strip()]
    return []


def extract_hashtags(record: dict[str, Any]) -> list[str]:
    explicit: list[str] = []
    for key in HASHTAG_KEYS:
        explicit.extend(_split_hashtag_value(record.get(key)))

    text = _first_text(record)
    from_text = HASHTAG_PATTERN.findall(text)
    tags = explicit + from_text
    normalized = []
    seen = set()
    for tag in tags:
        tag = tag.strip().lstrip("#")
        if not tag:
            continue
        hashtag = f"#{tag}"
        key = hashtag.lower()
        if key not in seen:
            seen.add(key)
            normalized.append(hashtag)
    return normalized


def summarize_export(path: str | Path) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for record in load_export(path):
        text = _first_text(record)
        if not text:
            continue
        sentiment = get_sentiment(text)
        hashtags = extract_hashtags(record) or ["#imported"]
        for hashtag in hashtags:
            grouped[hashtag].append(float(sentiment["compound"]))

    summary = []
    for hashtag, compounds in grouped.items():
        average = sum(compounds) / len(compounds)
        label = "positive" if average >= 0.05 else "negative" if average <= -0.05 else "neutral"
        summary.append(
            {
                "hashtag": hashtag,
                "tweet_count": len(compounds),
                "sentiment": label,
                "compound": round(average, 4),
            }
        )
    return sorted(summary, key=lambda row: (-row["tweet_count"], row["hashtag"].lower()))


def import_export(path: str | Path) -> list[dict[str, Any]]:
    summary = summarize_export(path)
    if not summary:
        return []

    init_db()
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sentiment (
            id SERIAL PRIMARY KEY,
            hashtag TEXT NOT NULL,
            sentiment TEXT NOT NULL,
            compound FLOAT NOT NULL,
            tweet_count INTEGER NOT NULL,
            analyzed_at TIMESTAMP DEFAULT NOW()
        );
        """
    )
    imported_at = datetime.utcnow()
    for row in summary:
        cur.execute(
            "INSERT INTO trends (hashtag, tweet_count, fetched_at) VALUES (%s, %s, %s)",
            (row["hashtag"], row["tweet_count"], imported_at),
        )
        cur.execute(
            "INSERT INTO sentiment (hashtag, sentiment, compound, tweet_count, analyzed_at) VALUES (%s, %s, %s, %s, %s)",
            (row["hashtag"], row["sentiment"], row["compound"], row["tweet_count"], imported_at),
        )
    conn.commit()
    cur.close()
    conn.close()
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python app/tweetclaw_import.py path/to/tweetclaw-export.jsonl")
    imported = import_export(sys.argv[1])
    print(f"Imported {len(imported)} hashtag summaries.")
