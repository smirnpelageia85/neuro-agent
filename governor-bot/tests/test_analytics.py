import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analytics import weekly_stats, should_alert, format_week_message


HISTORY_7_DAYS = [
    {"date": "2026-06-17", "reputation_score": 72},
    {"date": "2026-06-16", "reputation_score": 68},
    {"date": "2026-06-15", "reputation_score": 65},
    {"date": "2026-06-14", "reputation_score": 70},
    {"date": "2026-06-13", "reputation_score": 55},
    {"date": "2026-06-12", "reputation_score": 60},
    {"date": "2026-06-11", "reputation_score": 75},
]


def test_weekly_stats_returns_dict():
    result = weekly_stats(HISTORY_7_DAYS)
    assert isinstance(result, dict)


def test_weekly_stats_average_score():
    result = weekly_stats(HISTORY_7_DAYS)
    expected_avg = round(sum(r["reputation_score"] for r in HISTORY_7_DAYS) / len(HISTORY_7_DAYS))
    assert result["average_score"] == expected_avg


def test_weekly_stats_best_day():
    result = weekly_stats(HISTORY_7_DAYS)
    assert result["best_day"]["date"] == "2026-06-11"
    assert result["best_day"]["score"] == 75


def test_weekly_stats_worst_day():
    result = weekly_stats(HISTORY_7_DAYS)
    assert result["worst_day"]["date"] == "2026-06-13"
    assert result["worst_day"]["score"] == 55


def test_weekly_stats_trend_positive():
    # newest days better than oldest → positive trend
    history = [
        {"date": "2026-06-17", "reputation_score": 80},
        {"date": "2026-06-16", "reputation_score": 70},
        {"date": "2026-06-15", "reputation_score": 60},
    ]
    result = weekly_stats(history)
    assert result["trend"] > 0


def test_weekly_stats_trend_negative():
    history = [
        {"date": "2026-06-17", "reputation_score": 50},
        {"date": "2026-06-16", "reputation_score": 65},
        {"date": "2026-06-15", "reputation_score": 80},
    ]
    result = weekly_stats(history)
    assert result["trend"] < 0


def test_weekly_stats_empty_list():
    result = weekly_stats([])
    assert result["average_score"] is None
    assert result["best_day"] is None
    assert result["worst_day"] is None


def test_should_alert_triggers_on_big_drop():
    assert should_alert(today_score=45, yesterday_score=72) is True


def test_should_alert_no_trigger_on_small_drop():
    assert should_alert(today_score=65, yesterday_score=72) is False


def test_should_alert_no_trigger_when_improving():
    assert should_alert(today_score=80, yesterday_score=60) is False


def test_should_alert_no_trigger_when_no_yesterday():
    assert should_alert(today_score=45, yesterday_score=None) is False


def test_format_week_message_returns_string():
    stats = weekly_stats(HISTORY_7_DAYS)
    msg = format_week_message(HISTORY_7_DAYS, stats)
    assert isinstance(msg, str)
    assert len(msg) > 50


def test_format_week_message_contains_average():
    stats = weekly_stats(HISTORY_7_DAYS)
    msg = format_week_message(HISTORY_7_DAYS, stats)
    assert str(stats["average_score"]) in msg
