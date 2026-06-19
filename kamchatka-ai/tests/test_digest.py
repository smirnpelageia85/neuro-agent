import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from llm.digest import DigestBuilder


@pytest.mark.asyncio
async def test_digest_calls_claude_with_items():
    items = [
        {"source": "@kamchatka41", "text": "Губернатор посетил рыбный завод", "published": "20.06 07:00"},
        {"source": "tass", "text": "Камчатка нарастила добычу лосося", "published": "20.06 06:00"},
    ]

    fake_response = MagicMock()
    fake_response.content = [MagicMock(text="🏛 Официальные источники\n— Рыбный завод...")]

    builder = DigestBuilder(api_key="fake")

    with patch.object(builder._client.messages, "create", new=AsyncMock(return_value=fake_response)):
        result = await builder.build(items, top_topics=["путина"])

    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_digest_empty_items_returns_empty():
    builder = DigestBuilder(api_key="fake")
    result = await builder.build([], top_topics=[])
    assert result == ""


@pytest.mark.asyncio
async def test_digest_includes_top_topics_hint():
    items = [{"source": "tass", "text": "Путина на Камчатке", "published": "20.06"}]
    fake_response = MagicMock()
    fake_response.content = [MagicMock(text="Ответ с темой путина")]

    builder = DigestBuilder(api_key="fake")

    captured = {}

    async def mock_create(**kwargs):
        captured["messages"] = kwargs.get("messages", [])
        return fake_response

    with patch.object(builder._client.messages, "create", new=mock_create):
        await builder.build(items, top_topics=["путина", "туризм"])

    user_content = captured["messages"][0]["content"]
    assert "путина" in user_content
    assert "туризм" in user_content
