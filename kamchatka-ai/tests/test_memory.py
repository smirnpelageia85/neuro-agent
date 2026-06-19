import os
import time
import pytest

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from memory.session import SessionMemory
from memory.short_term import ShortTermMemory


def test_session_add_and_get():
    mem = SessionMemory(window=3)
    mem.add("user", "привет")
    mem.add("assistant", "здравствуйте")
    mem.add("user", "как дела")
    mem.add("user", "ещё одно")  # вытолкнет первое
    msgs = mem.get_messages()
    assert len(msgs) == 3
    assert msgs[0]["content"] == "здравствуйте"


def test_session_clear():
    mem = SessionMemory(window=5)
    mem.add("user", "вопрос")
    mem.clear()
    assert mem.get_messages() == []


@pytest.mark.asyncio
async def test_short_term_mark_and_filter(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    stm = ShortTermMemory(db_file)

    items = [
        {"text": "новость A", "source": "tass"},
        {"text": "новость B", "source": "ria"},
    ]

    filtered = await stm.filter_new(items)
    assert len(filtered) == 2

    await stm.mark_seen(items)

    filtered_again = await stm.filter_new(items)
    assert len(filtered_again) == 0


@pytest.mark.asyncio
async def test_short_term_ttl_cleanup(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    stm = ShortTermMemory(db_file)
    items = [{"text": "старая новость", "source": "test"}]
    await stm.mark_seen(items)

    import aiosqlite
    old_ts = time.time() - 8 * 86400
    async with aiosqlite.connect(db_file) as conn:
        await conn.execute("UPDATE seen_items SET shown_at = ?", (old_ts,))
        await conn.commit()

    await stm.cleanup_old(ttl_days=7)

    filtered = await stm.filter_new(items)
    assert len(filtered) == 1  # запись удалена, новость снова «новая»


@pytest.mark.asyncio
async def test_long_term_topic_increment(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    from memory.long_term import LongTermMemory
    ltm = LongTermMemory(db_file, profile_path=str(tmp_path / "profile.json"))

    await ltm.record_topic("путина")
    await ltm.record_topic("путина")
    await ltm.record_topic("туризм")

    top = await ltm.top_topics(n=2)
    assert top[0] == "путина"
    assert top[1] == "туризм"


def test_long_term_profile_save_load(tmp_path):
    from memory.long_term import LongTermMemory
    profile_path = str(tmp_path / "profile.json")
    ltm = LongTermMemory(":memory:", profile_path=profile_path)

    ltm.update_profile({"digest_hour": 7, "detail_level": "brief"})
    loaded = ltm.load_profile()
    assert loaded["digest_hour"] == 7
    assert loaded["detail_level"] == "brief"
