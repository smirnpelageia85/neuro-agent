import pytest
from unittest.mock import patch, MagicMock
import json
from analyzer import analyze_items, calculate_reputation

_SAMPLE_ITEMS = [
    {"title": "Туристический поток вырос на 23%", "summary": "Рекорд летнего сезона", "source": "Kam24"},
    {"title": "Жалобы на ЖКХ в Елизово", "summary": "Жители недовольны отоплением", "source": "ТАСС"},
]

_MOCK_CLAUDE_RESPONSE = json.dumps([
    {"num": 1, "sentiment": "позитив", "summary": "Туристический поток на Камчатке достиг рекорда.", "priority": "средний"},
    {"num": 2, "sentiment": "негатив", "summary": "Жители Елизово жалуются на проблемы с ЖКХ.", "priority": "высокий"},
])


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_adds_sentiment(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.return_value.content = [MagicMock(text=_MOCK_CLAUDE_RESPONSE)]

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert len(result) == 2
    assert result[0]["sentiment"] == "позитив"
    assert result[1]["sentiment"] == "негатив"


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_adds_ai_summary(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.return_value.content = [MagicMock(text=_MOCK_CLAUDE_RESPONSE)]

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert "ai_summary" in result[0]
    assert len(result[0]["ai_summary"]) > 0


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_fallback_on_api_error(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.side_effect = Exception("API unavailable")

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert len(result) == 2
    assert result[0]["sentiment"] == "нейтрально"
    assert result[0]["ai_summary"] == _SAMPLE_ITEMS[0]["summary"][:200]


def test_analyze_items_empty_list():
    result = analyze_items([], "test_key", "Владимир Викторович")
    assert result == []


def test_calculate_reputation_score():
    items = [
        {"sentiment": "позитив"},
        {"sentiment": "позитив"},
        {"sentiment": "позитив"},
        {"sentiment": "негатив"},
    ]
    rep = calculate_reputation(items)
    assert rep["score"] == 75
    assert rep["positive"] == 3
    assert rep["negative"] == 1


def test_calculate_reputation_empty():
    rep = calculate_reputation([])
    assert rep["score"] == 50
    assert rep["total"] == 0
