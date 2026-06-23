import os
import pytest

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

import aiosqlite
from db.models import init_db


@pytest.mark.asyncio
async def test_init_db_creates_tables(tmp_path):
    db_file = str(tmp_path / "test.db")
    await init_db(db_file)
    async with aiosqlite.connect(db_file) as conn:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = {row[0] for row in await cursor.fetchall()}
    assert "seen_items" in tables
    assert "digests" in tables
    assert "alerts" in tables
    assert "topic_counters" in tables
    assert "instructions" in tables


@pytest.mark.asyncio
async def test_instructions_crud(tmp_path):
    """Поручение можно записать и прочитать из БД."""
    import time

    db_file = str(tmp_path / "test.db")
    await init_db(db_file)
    async with aiosqlite.connect(db_file) as db:
        await db.execute(
            "INSERT INTO instructions (created_at, text, status) VALUES (?, ?, ?)",
            (time.time(), "Минстрою подготовить смету к 1 июля", "confirmed"),
        )
        await db.commit()
        async with db.execute("SELECT text, status FROM instructions") as cur:
            row = await cur.fetchone()
    assert row is not None
    assert "Минстрою" in row[0]
    assert row[1] == "confirmed"
