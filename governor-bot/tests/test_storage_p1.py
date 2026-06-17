import pytest
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(storage, "DB_PATH", db_path)
    storage.init_db()
    yield


def test_save_digest_with_score_stores_score():
    storage.save_digest("2026-06-17", "Дайджест текст", score=72)
    rows = storage.get_digest_history(days=7)
    assert len(rows) == 1
    assert rows[0]["reputation_score"] == 72


def test_save_digest_without_score_stores_none():
    storage.save_digest("2026-06-17", "Дайджест текст")
    rows = storage.get_digest_history(days=7)
    assert rows[0]["reputation_score"] is None


def test_get_digest_history_returns_last_n_days():
    today = date.today()
    for i in range(10):
        d = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        storage.save_digest(d, f"Дайджест {i}", score=60 + i)
    rows = storage.get_digest_history(days=7)
    assert len(rows) == 7


def test_get_digest_history_ordered_newest_first():
    storage.save_digest("2026-06-15", "Старый", score=50)
    storage.save_digest("2026-06-17", "Новый", score=70)
    rows = storage.get_digest_history(days=30)
    assert rows[0]["date"] == "2026-06-17"
    assert rows[1]["date"] == "2026-06-15"


def test_get_digest_history_empty_when_no_data():
    rows = storage.get_digest_history(days=7)
    assert rows == []


def test_get_digest_by_date_returns_correct_row():
    storage.save_digest("2026-06-17", "Нужный дайджест", score=68)
    storage.save_digest("2026-06-16", "Другой дайджест", score=55)
    row = storage.get_digest_by_date("2026-06-17")
    assert row is not None
    assert row["content"] == "Нужный дайджест"
    assert row["reputation_score"] == 68


def test_get_digest_by_date_returns_none_if_not_found():
    row = storage.get_digest_by_date("2026-01-01")
    assert row is None
