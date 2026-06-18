import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage
from collectors.max_common import normalize_channel
from collectors.max_receiver import _store_update
from collectors.max_ch import collect_max


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def test_normalize_channel_lowercases_strips_and_removes_at():
    assert normalize_channel("  @Kamchatka_News ") == "kamchatka_news"


def _update(title):
    return {
        "update_type": "message_created",
        "message": {
            "body": {"mid": "m1", "text": "пост"},
            "recipient": {"chat_type": "channel", "chat_id": -1, "chat_title": title},
        },
    }


def test_store_matches_subscription_case_insensitively():
    # user subscribed as "Kamchatka_News", API delivers title "kamchatka_news"
    subscribed = {normalize_channel("Kamchatka_News")}
    assert _store_update(_update("kamchatka_news"), subscribed) is True


def test_collect_max_matches_user_name_despite_case():
    # receiver stored under normalized title; user lists channel with different case
    subscribed = {normalize_channel("KAMCHATKA_NEWS")}
    _store_update(_update("kamchatka_news"), subscribed)
    items = collect_max(["Kamchatka_News"])
    assert len(items) == 1
