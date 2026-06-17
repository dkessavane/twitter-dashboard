import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../app"))

from analyzer import get_sentiment


def test_positive_text():
    result = get_sentiment("I love this so much, it's absolutely amazing!")
    assert result["label"] == "positive"
    assert result["compound"] > 0


def test_negative_text():
    result = get_sentiment("This is terrible, I hate it completely.")
    assert result["label"] == "negative"
    assert result["compound"] < 0


def test_neutral_text():
    result = get_sentiment("The event starts at 3pm.")
    assert result["label"] == "neutral"


def test_compound_range():
    result = get_sentiment("Whatever")
    assert -1.0 <= result["compound"] <= 1.0
