import pytest
from unittest.mock import patch, MagicMock
from collectors.weather import fetch_weather


@patch("collectors.weather.requests.get")
def test_fetch_weather_returns_temperature(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "main": {"temp": 8.7},
        "weather": [{"description": "переменная облачность"}],
    }
    mock_get.return_value = mock_resp

    result = fetch_weather("test_key")
    assert result["temp"] == 9
    assert "облач" in result["description"]
    assert result["city"] == "Петропавловск-Камчатский"


@patch("collectors.weather.requests.get")
def test_fetch_weather_rounds_temperature(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "main": {"temp": -3.2},
        "weather": [{"description": "ясно"}],
    }
    mock_get.return_value = mock_resp

    result = fetch_weather("test_key")
    assert result["temp"] == -3


@patch("collectors.weather.requests.get")
def test_fetch_weather_returns_fallback_on_error(mock_get):
    mock_get.side_effect = Exception("Timeout")

    result = fetch_weather("test_key")
    assert result["temp"] is None
    assert result["city"] == "Петропавловск-Камчатский"
