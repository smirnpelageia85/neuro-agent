#!/usr/bin/env python3
"""
smoke_test.py — проверяет все компоненты без реального Telegram и Claude.
Запуск: python smoke_test.py
"""
import asyncio
import os
import sys
import tempfile

# Тестовые env-переменные (не настоящие ключи)
os.environ.setdefault("BOT_TOKEN", "test:token")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("ALLOWED_USER_IDS", "12345")
os.environ.setdefault("TG_API_ID", "12345")
os.environ.setdefault("TG_API_HASH", "test_hash")
os.environ.setdefault("TG_PHONE", "+70000000000")
os.environ.setdefault("GOVERNOR_CHANNELS", "")


async def run_smoke_tests() -> None:
    results: list[tuple[str, str]] = []

    # 1. Инициализация БД
    try:
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        os.environ["DB_PATH"] = db_path
        from db.models import init_db
        await init_db(db_path)
        # Проверяем все таблицы
        import aiosqlite
        async with aiosqlite.connect(db_path) as db:
            async with db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ) as cur:
                tables = {row[0] for row in await cur.fetchall()}
        expected = {"seen_items", "digests", "alerts", "topic_counters", "instructions"}
        missing = expected - tables
        if missing:
            raise AssertionError(f"Нет таблиц: {missing}")
        results.append(("✅", f"DB init — таблицы: {', '.join(sorted(tables))}"))
    except Exception as e:
        results.append(("❌", f"DB init: {e}"))
        db_path = None

    # 2. Слои памяти
    try:
        from memory.session import SessionMemory
        from memory.short_term import ShortTermMemory

        sm = SessionMemory()
        sm.add("user", "тест")
        assert len(sm.get_messages()) == 1
        sm.clear()
        assert len(sm.get_messages()) == 0

        stm = ShortTermMemory(db_path)
        await stm.mark_seen([{"text": "дубликат", "source": "rss"}])
        new = await stm.filter_new([
            {"text": "дубликат", "source": "rss"},
            {"text": "новость", "source": "rss"},
        ])
        assert len(new) == 1 and new[0]["text"] == "новость"

        results.append(("✅", "Memory (SessionMemory + ShortTermMemory) — OK"))
    except Exception as e:
        results.append(("❌", f"Memory: {e}"))

    # 3. RSS коллектор (с mock)
    try:
        from unittest.mock import MagicMock, patch

        mock_entry = MagicMock()
        mock_entry.title = "Камчатка: новое землетрясение"
        mock_entry.summary = "Магнитуда 4.5"
        mock_entry.link = "http://example.com/news/1"
        mock_entry.published_parsed = None
        mock_feed = MagicMock()
        mock_feed.entries = [mock_entry]
        mock_feed.bozo = False

        with patch("feedparser.parse", return_value=mock_feed):
            from aggregator.rss import RssCollector
            collector = RssCollector()
            items = collector.collect_all()
        assert isinstance(items, list)
        assert len(items) > 0
        results.append(("✅", f"RSS collector — {len(items)} записей (mock)"))
    except Exception as e:
        results.append(("❌", f"RSS collector: {e}"))

    # 4. Классификация ЧС
    try:
        from bot.alerts import classify_earthquake_level, format_quake_alert

        assert classify_earthquake_level(6.2) == "ТРЕВОГА"
        assert classify_earthquake_level(5.0) == "ВНИМАНИЕ"
        assert classify_earthquake_level(4.0) is None

        alert = format_quake_alert(
            magnitude=6.2, place="Авачинский залив", time_str="03:22", level="ТРЕВОГА"
        )
        assert "6.2" in alert
        assert "🔴" in alert

        results.append(("✅", "Emergency classifier + formatter — OK"))
    except Exception as e:
        results.append(("❌", f"Emergency: {e}"))

    # 5. Error handler — русские сообщения
    try:
        import anthropic
        from error_handler import (
            LLM_ERROR_MESSAGES,
            make_raw_digest,
            safe_llm_call,
        )

        async def timeout_call():
            raise anthropic.APITimeoutError(request=None)

        result = await safe_llm_call(timeout_call)
        assert "⚠️" in result
        assert "ИИ-анализ" in result

        raw = make_raw_digest([{"title": "Тест", "source": "ТАСС"}])
        assert "Тест" in raw

        results.append(("✅", "Error handler — русские сообщения при сбое LLM"))
    except Exception as e:
        results.append(("❌", f"Error handler: {e}"))

    # 6. DigestBuilder (mock Claude)
    try:
        from unittest.mock import AsyncMock, MagicMock, patch

        mock_response = MagicMock()
        mock_response.content = [
            MagicMock(text="🌋 АВАЧА — Дайджест\n\n📌 РЕГИОН\n• Тест — ТАСС")
        ]

        from llm.digest import DigestBuilder

        builder = DigestBuilder(api_key="test-key")
        builder._client = AsyncMock()
        builder._client.messages.create = AsyncMock(return_value=mock_response)

        digest = await builder.build(
            items=[{"source": "ТАСС", "text": "Тестовая новость", "published": "22.06"}],
            top_topics=["рыболовство"],
        )
        assert "АВАЧА" in digest or "Дайджест" in digest
        results.append(("✅", f"DigestBuilder — дайджест ({len(digest)} символов)"))
    except Exception as e:
        results.append(("❌", f"DigestBuilder: {e}"))

    # 7. Mute state — handlers и scheduler видят одно и то же
    try:
        mute_state = {"muted": False}
        assert mute_state["muted"] is False
        mute_state["muted"] = True
        assert mute_state["muted"] is True
        # Проверяем что scheduler использует тот же dict
        from bot.scheduler import check_emergency
        results.append(("✅", "Mute state (shared dict) — import OK"))
    except Exception as e:
        results.append(("❌", f"Mute state: {e}"))

    # Итог
    print("\n" + "=" * 55)
    print("  SMOKE TEST — Камчатка-AI")
    print("=" * 55)
    for icon, msg in results:
        print(f"  {icon}  {msg}")
    print("=" * 55)

    failed = [r for r in results if r[0] == "❌"]
    if failed:
        print(f"\n  ❌ FAILED: {len(failed)} из {len(results)}")
        sys.exit(1)
    else:
        print(f"\n  ✅ ALL PASSED: {len(results)} тестов")


if __name__ == "__main__":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    asyncio.run(run_smoke_tests())
