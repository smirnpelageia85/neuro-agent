import pytest
import time as time_module
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from collectors.rss import fetch_rss


def _make_entry(title: str, hours_ago: float = 1.0) -> MagicMock:
    pub_dt = datetime.utcnow() - timedelta(hours=hours_ago)
    entry = MagicMock()
    entry.title = title
    entry.link = f"https://example.com/{title.replace(' ', '-')}"
    entry.get = lambda k, default=None: {
        "title": title,
        "link": entry.link,
        "summary": "Test summary content",
        "published_parsed": pub_dt.timetuple(),
    }.get(k, default)
    return entry


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_returns_recent_items(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Камчатка новость", hours_ago=2)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    assert len(items) >= 1
    assert items[0]["title"] == "Камчатка новость"
    assert "source" in items[0]
    assert "url" in items[0]
    assert "type" in items[0]


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_skips_old_items(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Old News", hours_ago=48)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    assert items == []


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_handles_feed_error_gracefully(mock_parse):
    mock_parse.side_effect = Exception("Connection refused")
    items = fetch_rss(hours_back=24)
    assert items == []


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_item_has_required_keys(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Test Item", hours_ago=1)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    required_keys = {"title", "url", "summary", "source", "type", "published"}
    assert required_keys.issubset(set(items[0].keys()))
