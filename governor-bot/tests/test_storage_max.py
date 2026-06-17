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
