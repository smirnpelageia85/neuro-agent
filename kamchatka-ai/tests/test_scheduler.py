from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.mark.asyncio
async def test_send_digest_skips_when_no_new_items():
    """Если нет новых материалов — дайджест не отправляется."""
    bot = AsyncMock()
    tg_collector = AsyncMock()
    tg_collector.collect.return_value = []
    short_term = AsyncMock()
    short_term.filter_new.return_value = []
    long_term = AsyncMock()
    long_term.top_topics.return_value = []
    digest_builder = AsyncMock()
    digest_builder.build.return_value = ""

    with patch("bot.scheduler.RssCollector") as MockRss:
        MockRss.return_value.collect_all.return_value = []
        from bot.scheduler import send_digest

        await send_digest(
            bot=bot,
            chat_id=123,
            digest_builder=digest_builder,
            short_term=short_term,
            long_term=long_term,
            tg_collector=tg_collector,
        )

    bot.send_message.assert_not_called()


@pytest.mark.asyncio
async def test_send_digest_sends_when_items_present():
    """При наличии новых материалов дайджест отправляется."""
    bot = AsyncMock()
    items = [{"source": "rss", "title": "Тест", "text": "Новость", "url": "http://x.com"}]
    tg_collector = AsyncMock()
    tg_collector.collect.return_value = []
    short_term = AsyncMock()
    short_term.filter_new.return_value = items
    long_term = AsyncMock()
    long_term.top_topics.return_value = []
    digest_builder = AsyncMock()
    digest_builder.build.return_value = "📰 Дайджест: Новость"

    with patch("bot.scheduler.RssCollector") as MockRss:
        MockRss.return_value.collect_all.return_value = items
        from bot.scheduler import send_digest

        await send_digest(
            bot=bot,
            chat_id=123,
            digest_builder=digest_builder,
            short_term=short_term,
            long_term=long_term,
            tg_collector=tg_collector,
        )

    bot.send_message.assert_called_once()
    call_text = str(bot.send_message.call_args)
    assert "Дайджест" in call_text


@pytest.mark.asyncio
async def test_check_emergency_muted_skips_vnimanie():
    """В режиме тишины ВНИМАНИЕ (M4.5–5.4) не отправляется."""
    bot = AsyncMock()
    fake_quake = {
        "magnitude": 5.0,
        "place": "Камчатка",
        "time_str": "03:00",
        "time_utc": __import__("datetime").datetime(2026, 6, 22, 3, 0),
    }

    with patch("bot.scheduler.UsgsCollector") as MockUsgs:
        MockUsgs.return_value.fetch_recent.return_value = [fake_quake]
        from bot.scheduler import check_emergency, _seen_quake_ids

        _seen_quake_ids.clear()
        await check_emergency(bot=bot, chat_id=123, mute_state={"muted": True})

    bot.send_message.assert_not_called()


@pytest.mark.asyncio
async def test_check_emergency_muted_sends_trevoga():
    """В режиме тишины ТРЕВОГА (M≥5.5) всё равно отправляется."""
    bot = AsyncMock()
    fake_quake = {
        "magnitude": 6.2,
        "place": "Авачинский залив",
        "time_str": "03:00",
        "time_utc": __import__("datetime").datetime(2026, 6, 22, 4, 0),
    }

    with patch("bot.scheduler.UsgsCollector") as MockUsgs:
        MockUsgs.return_value.fetch_recent.return_value = [fake_quake]
        from bot.scheduler import check_emergency, _seen_quake_ids

        _seen_quake_ids.clear()
        await check_emergency(bot=bot, chat_id=123, mute_state={"muted": True})

    bot.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_check_emergency_no_mute_sends_vnimanie():
    """Без режима тишины ВНИМАНИЕ тоже отправляется."""
    bot = AsyncMock()
    fake_quake = {
        "magnitude": 4.8,
        "place": "Петропавловск",
        "time_str": "12:00",
        "time_utc": __import__("datetime").datetime(2026, 6, 22, 5, 0),
    }

    with patch("bot.scheduler.UsgsCollector") as MockUsgs:
        MockUsgs.return_value.fetch_recent.return_value = [fake_quake]
        from bot.scheduler import check_emergency, _seen_quake_ids

        _seen_quake_ids.clear()
        await check_emergency(bot=bot, chat_id=123, mute_state={"muted": False})

    bot.send_message.assert_called_once()
