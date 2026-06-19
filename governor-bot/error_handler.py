import logging

from anthropic import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
)


class LLMError(Exception):
    """Обёртка ошибки LLM: user_message для пользователя, dev_message для логов."""

    def __init__(self, user_message: str, dev_message: str):
        self.user_message = user_message
        self.dev_message = dev_message
        super().__init__(dev_message)


def classify_anthropic_error(e: Exception) -> LLMError:
    """Преобразовать техническую ошибку Claude API в человекочитаемое сообщение."""
    if isinstance(e, AuthenticationError):
        return LLMError(
            "ИИ-анализ временно недоступен (проблема с авторизацией). Обратитесь к администратору.",
            f"Claude AuthenticationError: {e}",
        )
    if isinstance(e, RateLimitError):
        return LLMError(
            "ИИ-анализ пропущен: превышен лимит запросов. Дайджест сформирован без тональности.",
            f"Claude RateLimitError: {e}",
        )
    if isinstance(e, APITimeoutError):
        return LLMError(
            "ИИ-анализ пропущен: превышено время ожидания. Дайджест сформирован без тональности.",
            f"Claude APITimeoutError: {e}",
        )
    if isinstance(e, APIConnectionError):
        return LLMError(
            "ИИ-анализ недоступен: нет соединения с сервером. Дайджест сформирован без тональности.",
            f"Claude APIConnectionError: {e}",
        )
    if isinstance(e, APIStatusError):
        return LLMError(
            f"ИИ-анализ вернул ошибку (код {e.status_code}). Дайджест сформирован без тональности.",
            f"Claude APIStatusError {e.status_code}: {e.message}",
        )
    return LLMError(
        "ИИ-анализ временно недоступен. Дайджест сформирован без тональности.",
        f"Unexpected LLM error: {type(e).__name__}: {e}",
    )


def user_friendly_digest_error(e: Exception) -> str:
    """Вернуть русское сообщение об ошибке дайджеста для отправки пользователю."""
    msg = str(e).lower()
    if "authentication" in msg or "api_key" in msg or "401" in msg:
        return "⚠️ Дайджест не сформирован: проблема с API-ключом. Обратитесь к администратору."
    if "timeout" in msg or "connection" in msg or "connect" in msg:
        return "⚠️ Дайджест не сформирован: сервер ИИ недоступен. Попробуйте /утро через 10 минут."
    if "rate" in msg or "429" in msg:
        return "⚠️ Дайджест не сформирован: слишком много запросов к ИИ. Попробуйте через час."
    return "⚠️ Дайджест не сформирован из-за технической ошибки. Попробуйте /утро позже."


def log_llm_error(e: Exception, context: str = "") -> None:
    """Залогировать техническую ошибку LLM с контекстом."""
    prefix = f"[{context}] " if context else ""
    if isinstance(e, LLMError):
        logging.error(f"{prefix}{e.dev_message}")
    else:
        logging.error(f"{prefix}{type(e).__name__}: {e}", exc_info=True)
