import pytest
import anthropic
from error_handler import safe_llm_call, LLM_ERROR_MESSAGES, make_raw_digest


@pytest.mark.asyncio
async def test_timeout_returns_russian_message():
    async def failing_call():
        raise anthropic.APITimeoutError(request=None)

    result = await safe_llm_call(failing_call)
    assert result == LLM_ERROR_MESSAGES["timeout"]
    assert "⚠️" in result
    assert "ИИ-анализ" in result


@pytest.mark.asyncio
async def test_rate_limit_returns_russian_message():
    from unittest.mock import MagicMock

    mock_response = MagicMock()
    mock_response.request = MagicMock()

    async def failing_call():
        raise anthropic.RateLimitError(message="rate limit", response=mock_response, body={})

    result = await safe_llm_call(failing_call)
    assert result == LLM_ERROR_MESSAGES["rate_limit"]
    assert "⚠️" in result


@pytest.mark.asyncio
async def test_connection_error_returns_russian_message():
    async def failing_call():
        raise anthropic.APIConnectionError(request=None)

    result = await safe_llm_call(failing_call)
    assert result == LLM_ERROR_MESSAGES["connection"]


@pytest.mark.asyncio
async def test_success_returns_value():
    async def ok_call():
        return "дайджест готов"

    result = await safe_llm_call(ok_call)
    assert result == "дайджест готов"


@pytest.mark.asyncio
async def test_unknown_error_returns_generic():
    async def failing_call():
        raise RuntimeError("something broke")

    result = await safe_llm_call(failing_call)
    assert result == LLM_ERROR_MESSAGES["unknown"]


@pytest.mark.asyncio
async def test_fallback_overrides_default_message():
    async def failing_call():
        raise anthropic.APITimeoutError(request=None)

    result = await safe_llm_call(failing_call, fallback="мой резервный текст")
    assert result == "мой резервный текст"


def test_make_raw_digest_formats_items():
    items = [
        {"title": "Землетрясение на Камчатке", "source": "ТАСС"},
        {"title": "Вулкан Авача активизировался", "source": "kamgov"},
    ]
    result = make_raw_digest(items)
    assert "⚠️" in result
    assert "Землетрясение" in result
    assert "ТАСС" in result
    assert "🔄" in result


def test_make_raw_digest_empty_items():
    result = make_raw_digest([])
    assert "Нет материалов" in result
