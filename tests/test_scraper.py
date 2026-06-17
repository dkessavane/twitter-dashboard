import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../app"))

from scraper import _parse_nitter_trends


SAMPLE_HTML = """
<html><body>
  <a href="/search?q=%23Python">#Python</a>
  <a href="/search?q=%23Django">#Django</a>
  <a href="/search?q=%23OpenAI">#OpenAI</a>
</body></html>
"""


def test_parse_nitter_trends_returns_list():
    results = _parse_nitter_trends(SAMPLE_HTML, "https://nitter.net")
    assert isinstance(results, list)


def test_parse_nitter_trends_extracts_hashtags():
    results = _parse_nitter_trends(SAMPLE_HTML, "https://nitter.net")
    tags = [r["hashtag"] for r in results]
    assert "#Python" in tags
    assert "#Django" in tags


def test_parse_nitter_trends_max_20():
    big_html = "<html><body>" + "".join(
        f'<a href="/search?q=%23Tag{i}">#Tag{i}</a>' for i in range(30)
    ) + "</body></html>"
    results = _parse_nitter_trends(big_html, "https://nitter.net")
    assert len(results) <= 20
