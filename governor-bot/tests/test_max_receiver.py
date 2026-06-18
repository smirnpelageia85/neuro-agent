import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage
from collectors.max_receiver import _parse_update, _store_update


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def _sample_update():
    return {
        "update_type": "message_created",
        "message": {
            "body": {"mid": "msg-42", "text": "Новость из MAX-канала"},
            "recipient": {"chat_type": "channel", "chat_id": -100, "chat_title": "kamchatka_max"},
        },
    }


def test_parse_update_extracts_fields():
    parsed = _parse_update(_sample_update())
    assert parsed == {
        "channel": "kamchatka_max",
        "message_id": "msg-42",
        "text": "Новость из MAX-канала",
        "url": None,
    }


def test_parse_update_ignores_non_message():
    assert _parse_update({"update_type": "bot_started"}) is None


def test_parse_update_ignores_empty_text():
    upd = _sample_update()
    upd["message"]["body"]["text"] = "   "
    assert _parse_update(upd) is None


def test_store_update_saves_only_subscribed_channels():
    _store_update(_sample_update(), subscribed={"kamchatka_max"})
    assert len(storage.get_max_messages(["kamchatka_max"])) == 1


def test_store_update_skips_unsubscribed():
    _store_update(_sample_update(), subscribed={"other"})
    assert storage.get_max_messages(["kamchatka_max"]) == []
