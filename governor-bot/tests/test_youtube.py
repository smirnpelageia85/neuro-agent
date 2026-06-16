import pytest
from unittest.mock import patch, MagicMock
from collectors.youtube import fetch_youtube


def _mock_yt_response():
    return {
        "items": [
            {
                "id": {"videoId": "abc123"},
                "snippet": {
                    "title": "Камчатка — репортаж",
                    "description": "Свежий репортаж о Камчатке",
                    "channelTitle": "Россия 1",
                    "publishedAt": "2026-06-16T05:00:00Z",
                },
            }
        ]
    }


@patch("collectors.youtube.build")
def test_fetch_youtube_returns_videos(mock_build):
    mock_service = MagicMock()
    mock_build.return_value = mock_service
    mock_service.search().list().execute.return_value = _mock_yt_response()

    items = fetch_youtube("test_key", hours_back=24)
    assert len(items) >= 1
    assert items[0]["title"] == "Камчатка — репортаж"
    assert "youtube.com/watch" in items[0]["url"]
    assert items[0]["type"] == "video"


@patch("collectors.youtube.build")
def test_fetch_youtube_handles_api_error(mock_build):
    mock_build.side_effect = Exception("Quota exceeded")
    items = fetch_youtube("test_key")
    assert items == []
