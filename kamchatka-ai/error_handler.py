import logging
from typing import Callable

from openai import (
    APITimeoutError,
    RateLimitError,
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
)

logger = logging.getLogger(__name__)

LLM_ERROR_MESSAGES = {
    "timeout": (
        "⚠️ ИИ-анализ занял слишком много времени. "
        "Попробуйте позже или задайте более короткий вопрос."
    ),
    "rate_limit": (
        "⚠️ Превышен лимит запросов к ИИ. "
        "Следующий запрос доступен через минуту."
    ),
    "connection": (
        "⚠️ Нет связи с ИИ-сервисом. "
        "Дайджест будет отправлен без аналитики."
    ),
    "auth": (
        "⚠️ Ошибка авторизации ИИ-сервиса. "
        "Сообщите администратору."
    ),
    "bad_request": (
        "⚠️ Не удалось обработать запрос. "
        "Попробуйте перефразировать вопрос."
    ),
    "unknown": (
        "⚠️ Произошла непредвиденная ошибка. "
        "Попробуйте позже."
    ),
}

DIGEST_FALLBACK_TEMPLATE = (
    "⚠️ AI-анализ временно недоступен. Отправляю заголовки без аналитики:\n\n"
    "{raw_items}\n\n"
    "🔄 Повторная попытка будет при следующем дайджесте."
)


async def safe_llm_call(call: Callable, fallback: str | None = None) -> str:
    """
    Обёртка для любого вызова OpenRouter API.
    При ошибке возвращает русское сообщение, не поднимает исключение наружу.
    fallback — если передан, возвращается вместо стандартного сообщения об ошибке.
    """
    try:
        return await call()
    except APITimeoutError as e:
        logger.error("LLM timeout: %s", e)
        return fallback or LLM_ERROR_MESSAGES["timeout"]
    except RateLimitError as e:
        logger.warning("LLM rate limit: %s", e)
        return fallback or LLM_ERROR_MESSAGES["rate_limit"]
    except APIConnectionError as e:
        logger.error("LLM connection error: %s", e)
        return fallback or LLM_ERROR_MESSAGES["connection"]
    except AuthenticationError as e:
        logger.critical("LLM auth error: %s", e)
        return fallback or LLM_ERROR_MESSAGES["auth"]
    except BadRequestError as e:
        logger.error("LLM bad request: %s", e)
        return fallback or LLM_ERROR_MESSAGES["bad_request"]
    except Exception as e:
        logger.exception("Unexpected LLM error: %s", e)
        return fallback or LLM_ERROR_MESSAGES["unknown"]


def make_raw_digest(items: list[dict]) -> str:
    """Сырой дайджест без LLM — заголовки + источники (максимум 13 позиций)."""
    lines = []
    for item in items[:13]:
        source = item.get("source", "")
        title = item.get("title", item.get("text", "")[:100])
        lines.append(f"• {title} — {source}")
    raw = "\n".join(lines) if lines else "Нет материалов."
    return DIGEST_FALLBACK_TEMPLATE.format(raw_items=raw)
