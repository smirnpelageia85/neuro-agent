import pytest
from digest_builder import build_digest

_WEATHER = {"temp": 8, "description": "облачно", "city": "Петропавловск-Камчатский"}
_REPUTATION = {"score": 71, "positive": 30, "negative": 8, "neutral": 5, "total": 43}
_ITEMS = [
    {
        "title": "Туристический поток +23%", "url": "https://kam24.ru/1",
        "summary": "Рекорд сезона", "ai_summary": "Туристический поток на Камчатке вырос на 23%.",
        "sentiment": "позитив", "priority": "средний", "source": "Kam24", "type": "regional",
    },
    {
        "title": "Проблемы с дорогами в Мильково", "url": "https://t.me/ch/1",
        "summary": "Дороги плохие", "ai_summary": "Жители жалуются на состояние дорог в Мильково.",
        "sentiment": "негатив", "priority": "высокий", "source": "Telegram @kamchatka", "type": "telegram",
    },
]


def test_digest_contains_greeting():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "Доброе утро, Владимир Викторович" in text


def test_digest_contains_weather():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "+8°C" in text


def test_digest_contains_reputation_score():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "71%" in text


def test_digest_contains_urgent_section_for_high_priority():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "ТРЕБУЕТ ВНИМАНИЯ" in text
    assert "Проблемы с дорогами" in text


def test_digest_contains_negative_voices_section():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "ГОЛОС ЖИТЕЛЕЙ" in text


def test_digest_contains_saved_items_section():
    saved = [{"url": "https://example.com/report", "title": "Важный отчёт"}]
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, saved, "Владимир Викторович")
    assert "ОТМЕЧЕНО ЛИЧНО" in text
    assert "Важный отчёт" in text


def test_digest_weather_fallback_when_no_data():
    weather = {"temp": None, "description": "данные недоступны", "city": "Петропавловск-Камчатский"}
    text = build_digest(_ITEMS, weather, _REPUTATION, [], "Владимир Викторович")
    assert "данные недоступны" in text


def test_digest_returns_string():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert isinstance(text, str)
    assert len(text) > 100


def test_digest_contains_max_section_when_max_items_present():
    max_item = {
        "title": "Новость из MAX", "url": "https://max.ru/1",
        "summary": "текст", "ai_summary": "саммари",
        "sentiment": "нейтрально", "priority": "средний",
        "source": "MAX-канал", "type": "max",
    }
    text = build_digest(_ITEMS + [max_item], _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "MAX-КАНАЛЫ" in text
    assert "Новость из MAX" in text


def test_digest_no_max_section_when_no_max_items():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "MAX-КАНАЛЫ" not in text


def test_digest_footer_contains_next_digest_time():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович", digest_time="08:30")
    assert "08:30" in text
    assert "Следующий дайджест" in text


def test_digest_footer_default_time():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "07:00" in text
