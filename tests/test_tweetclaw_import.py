import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../app"))

from tweetclaw_import import extract_hashtags, summarize_export


def test_extract_hashtags_from_text_and_field():
    record = {
        "text": "Shipping a dashboard update for #Python and #AI",
        "hashtags": "DataViz, AI",
    }

    assert extract_hashtags(record) == ["#DataViz", "#AI", "#Python"]


def test_extract_hashtags_splits_whitespace_and_trims_list_values():
    assert extract_hashtags({"hashtags": "AI Python\tData"}) == ["#AI", "#Python", "#Data"]
    assert extract_hashtags({"tags": [" #AI ", " Python "]}) == ["#AI", "#Python"]


def test_summarize_jsonl_export_groups_hashtags(tmp_path):
    export_path = tmp_path / "tweetclaw.jsonl"
    records = [
        {"text": "I love this dashboard #Python", "created_at": "2026-07-04T00:00:00Z"},
        {"text": "This issue is terrible #Python", "created_at": "2026-07-04T00:01:00Z"},
        {"text": "Neutral update without tags"},
    ]
    export_path.write_text("\n".join(json.dumps(row) for row in records), encoding="utf-8")

    summary = summarize_export(export_path)

    python_row = next(row for row in summary if row["hashtag"] == "#Python")
    imported_row = next(row for row in summary if row["hashtag"] == "#imported")
    assert python_row["tweet_count"] == 2
    assert imported_row["tweet_count"] == 1
