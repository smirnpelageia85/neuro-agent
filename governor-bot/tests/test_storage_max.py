import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def test_add_channel_defaults_to_telegram():
    storage.add_channel("kamgov")
    assert storage.get_channels(platform="telegram") == ["kamgov"]
    assert storage.get_channels(platform="max") == []


def test_add_channel_with_max_platform():
    storage.add_channel("kam_max", platform="max")
    assert storage.get_channels(platform="max") == ["kam_max"]
    assert storage.get_channels(platform="telegram") == []


def test_get_channels_default_returns_telegram_only():
    storage.add_channel("tg_chan")
    storage.add_channel("max_chan", platform="max")
    assert storage.get_channels() == ["tg_chan"]


def test_same_name_different_platforms_coexist():
    assert storage.add_channel("dvuhimya") is True
    assert storage.add_channel("dvuhimya", platform="max") is True
    assert storage.get_channels(platform="telegram") == ["dvuhimya"]
    assert storage.get_channels(platform="max") == ["dvuhimya"]


def test_remove_channel_respects_platform():
    storage.add_channel("c1", platform="max")
    assert storage.remove_channel("c1", platform="telegram") is False
    assert storage.remove_channel("c1", platform="max") is True
    assert storage.get_channels(platform="max") == []


def test_get_all_channels_returns_platform():
    storage.add_channel("tg1")
    storage.add_channel("mx1", platform="max")
    rows = storage.get_all_channels()
    pairs = {(r["username"], r["platform"]) for r in rows}
    assert pairs == {("tg1", "telegram"), ("mx1", "max")}


from datetime import datetime, timedelta


def test_save_max_message_inserts_and_dedups():
    assert storage.save_max_message("kanal", "m1", "Текст поста", "https://max.ru/kanal/1") is True
    assert storage.save_max_message("kanal", "m1", "Текст поста", "https://max.ru/kanal/1") is False
    msgs = storage.get_max_messages(["kanal"])
    assert len(msgs) == 1
    assert msgs[0]["text"] == "Текст поста"
    assert msgs[0]["url"] == "https://max.ru/kanal/1"


def test_get_max_messages_filters_by_channel():
    storage.save_max_message("a", "1", "из a")
    storage.save_max_message("b", "1", "из b")
    msgs = storage.get_max_messages(["a"])
    assert [m["channel"] for m in msgs] == ["a"]


def test_get_max_messages_respects_hours_back():
    storage.save_max_message("a", "old", "старое")
    with storage.get_db() as conn:
        old_ts = (datetime.utcnow() - timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("UPDATE max_messages SET received_at = ? WHERE message_id = 'old'", (old_ts,))
    storage.save_max_message("a", "new", "свежее")
    msgs = storage.get_max_messages(["a"], hours_back=24)
    assert [m["message_id"] for m in msgs] == ["new"]


def test_get_max_messages_empty_for_unknown_channel():
    storage.save_max_message("a", "1", "x")
    assert storage.get_max_messages(["nope"]) == []


def test_get_max_messages_rejects_invalid_hours_back():
    with pytest.raises(ValueError):
        storage.get_max_messages(["a"], hours_back=0)
