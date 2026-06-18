import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage
from collectors.max_ch import collect_max


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def test_collect_max_returns_common_item_format():
    storage.save_max_message("kamnews", "10", "В Петропавловске открыли новую школу", "https://max.ru/kamnews/10")
    items = collect_max(["kamnews"])
    assert len(items) == 1
    item = items[0]
    assert item["title"]
    assert item["url"] == "https://max.ru/kamnews/10"
    assert item["type"] == "max"
    assert item["source"] == "MAX kamnews"
    assert "summary" in item and "published" in item


def test_collect_max_empty_when_no_channels():
    assert collect_max([]) == []


def test_collect_max_title_truncated():
    long_text = "А" * 300
    storage.save_max_message("c", "1", long_text)
    items = collect_max(["c"])
    assert len(items[0]["title"]) <= 100
