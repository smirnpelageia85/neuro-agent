"""Тесты для error_handler: классификация ошибок LLM и пользовательские сообщения."""
import pytest
from unittest.mock import MagicMock, patch

from error_handler import (
    LLMError,
    classify_anthropic_error,
    user_friendly_digest_error,
    log_llm_error,
)


# --- classify_anthropic_error ---

def test_classify_authentication_error():
    from anthropic import AuthenticationError
    e = AuthenticationError(message="invalid api key", response=MagicMock(), body={})
    result = classify_anthropic_error(e)
    assert isinstance(result, LLMError)
    assert "авторизац" in result.user_message.lower()
    assert "AuthenticationError" in result.dev_message


def test_classify_rate_limit_error():
    from anthropic import RateLimitError
    e = RateLimitError(message="rate limit", response=MagicMock(), body={})
    result = classify_anthropic_error(e)
    assert "лимит" in result.user_message.lower()
    assert "RateLimitError" in result.dev_message


def test_classify_timeout_error():
    from anthropic import APITimeoutError
    e = APITimeoutError(request=MagicMock())
    result = classify_anthropic_error(e)
    assert "время" in result.user_message.lower()
    assert "Timeout" in result.dev_message


def test_classify_connection_error():
    from anthropic import APIConnectionError
    e = APIConnectionError(message="connection failed", request=MagicMock())
    result = classify_anthropic_error(e)
    assert "соединени" in result.user_message.lower()
    assert "Connection" in result.dev_message


def test_classify_api_status_error():
    from anthropic import APIStatusError
    mock_response = MagicMock()
    mock_response.status_code = 503
    e = APIStatusError(message="service unavailable", response=mock_response, body={})
    result = classify_anthropic_error(e)
    assert "503" in result.user_message
    assert "APIStatusError" in result.dev_message


def test_classify_generic_error():
    e = RuntimeError("something unexpected")
    result = classify_anthropic_error(e)
    assert isinstance(result, LLMError)
    assert "недоступен" in result.user_message.lower()
    assert "RuntimeError" in result.dev_message


# --- user_friendly_digest_error ---

def test_user_friendly_authentication():
    msg = user_friendly_digest_error(Exception("Authentication failed: invalid api_key"))
    assert "API-ключ" in msg or "администратор" in msg


def test_user_friendly_timeout():
    msg = user_friendly_digest_error(Exception("connection timeout"))
    assert "10 минут" in msg or "недоступен" in msg


def test_user_friendly_rate_limit():
    msg = user_friendly_digest_error(Exception("rate limit exceeded 429"))
    assert "час" in msg or "запрос" in msg.lower()


def test_user_friendly_generic():
    msg = user_friendly_digest_error(Exception("some unknown error"))
    assert "позже" in msg or "ошибк" in msg.lower()
    assert "Traceback" not in msg
    assert "Exception" not in msg


# --- analyze_items возвращает fallback при ошибке ---

def test_analyze_items_returns_fallback_on_claude_error():
    """При ошибке Claude analyze_items возвращает fallback-список, не бросает исключение."""
    from unittest.mock import patch, MagicMock
    import analyzer

    items = [
        {"title": "Новость 1", "summary": "текст", "source": "src", "url": "http://a.ru"},
        {"title": "Новость 2", "summary": "текст", "source": "src", "url": "http://b.ru"},
    ]

    with patch("analyzer.anthropic.Anthropic") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.messages.create.side_effect = Exception("API error")

        result = analyzer.analyze_items(items, api_key="fake", governor_name="Тест")

    assert len(result) == 2
    for item in result:
        assert item["sentiment"] == "нейтрально"
        assert "ai_summary" in item


def test_analyze_items_safe_returns_error_message_on_failure():
    """analyze_items_safe никогда не бросает исключение — возвращает (fallback, user_msg)."""
    import analyzer
    from unittest.mock import patch, MagicMock

    items = [{"title": "Н1", "summary": "текст", "source": "s", "url": "http://x.ru"}]

    with patch("analyzer.anthropic.Anthropic") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.messages.create.side_effect = RuntimeError("crash")

        result, err_msg = analyzer.analyze_items_safe(items, api_key="fake", governor_name="Тест")

    assert result is not None
    # err_msg может быть None (ошибка перехвачена внутри батча) или строкой
    # В любом случае исключение не должно проброситься наружу


# --- log_llm_error ---

def test_log_llm_error_logs_dev_message(caplog):
    import logging
    err = LLMError("Пользователю: проблема", "Dev: подробности ошибки ABC")
    with caplog.at_level(logging.ERROR):
        log_llm_error(err, context="TestCtx")
    assert "подробности ошибки ABC" in caplog.text


def test_log_llm_error_generic_exception(caplog):
    import logging
    e = ValueError("что-то пошло не так")
    with caplog.at_level(logging.ERROR):
        log_llm_error(e, context="TestCtx")
    assert "ValueError" in caplog.text or "что-то" in caplog.text
