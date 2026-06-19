import os
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from aggregator.rss import RssCollector


def _fake_feed(entries):
    feed = MagicMock()
    feed.entries = entries
    return feed


def _entry(title, link, summary, published):
    e = MagicMock()
    e.title = title
    e.link = link
    e.get.side_effect = lambda k, d="": summary if k == "summary" else d
    e.published = published
    return e


def test_rss_parse_returns_items():
    collector = RssCollector()
    fake_entries = [
        _entry("Камчатка заголовок", "http://example.com/1", "Текст новости", "2026-06-20"),
    ]
    with patch("aggregator.rss.feedparser.parse", return_value=_fake_feed(fake_entries)):
        items = collector._parse_feed("http://fake.url", source="tass")
    assert len(items) == 1
    assert items[0]["source"] == "tass"
    assert items[0]["title"] == "Камчатка заголовок"
    assert "text" in items[0]


def test_rss_collect_all_handles_error():
    collector = RssCollector()
    with patch("aggregator.rss.feedparser.parse", side_effect=Exception("network error")):
        items = collector.collect_all()
    assert items == []


@pytest.mark.asyncio
async def test_telegram_collector_returns_items():
    from aggregator.telegram_ch import TelegramCollector

    fake_message = MagicMock()
    fake_message.id = 1
    fake_message.text = "Тестовое сообщение"
    fake_message.date = MagicMock()
    fake_message.date.strftime = lambda fmt: "20.06 10:00"
    fake_message.chat.username = "kamchatka41"

    collector = TelegramCollector(client=None, channels=["kamchatka41"])

    with patch.object(collector, "_fetch_channel", new=AsyncMock(return_value=[fake_message])):
        items = await collector.collect(hours=12)

    assert len(items) == 1
    assert items[0]["source"] == "@kamchatka41"
    assert items[0]["text"] == "Тестовое сообщение"


@pytest.mark.asyncio
async def test_telegram_collector_skips_on_error():
    from aggregator.telegram_ch import TelegramCollector

    collector = TelegramCollector(client=None, channels=["broken_channel"])
    with patch.object(collector, "_fetch_channel", new=AsyncMock(side_effect=Exception("no access"))):
        items = await collector.collect(hours=12)
    assert items == []
