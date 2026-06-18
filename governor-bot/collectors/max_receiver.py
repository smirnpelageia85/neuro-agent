"""Фоновый приёмник сообщений MAX (long-polling Bot API) → буфер storage.max_messages.

Запускается в отдельном демон-потоке из bot.py. На каждой итерации опрашивает
/updates, парсит сообщения каналов и сохраняет те, что относятся к отслеживаемым
MAX-каналам (storage.get_channels(platform="max")).
"""
import logging
import time

import requests

import storage
from collectors.max_common import normalize_channel

# Базовый URL MAX Bot API. При необходимости скорректировать под актуальный API.
MAX_API_BASE = "https://botapi.max.ru"
_POLL_TIMEOUT = 30  # сек, long-poll
_ERROR_BACKOFF = 15  # сек, пауза после ошибки сети


def _parse_update(update: dict):
    """Достать из апдейта поля канального сообщения или None, если это не оно."""
    if update.get("update_type") != "message_created":
        return None
    message = update.get("message") or {}
    body = message.get("body") or {}
    recipient = message.get("recipient") or {}
    if recipient.get("chat_type") != "channel":
        return None
    text = (body.get("text") or "").strip()
    if len(text) < 1:
        return None
    channel = normalize_channel(recipient.get("chat_title") or str(recipient.get("chat_id", "")))
    return {
        "channel": channel,
        "message_id": str(body.get("mid", "")),
        "text": text,
        "url": body.get("url"),
    }


def _store_update(update: dict, subscribed: set) -> bool:
    parsed = _parse_update(update)
    if not parsed or parsed["channel"] not in subscribed:
        return False
    return storage.save_max_message(
        parsed["channel"], parsed["message_id"], parsed["text"], parsed["url"]
    )


def _fetch_updates(token: str, marker):
    params = {"access_token": token, "timeout": _POLL_TIMEOUT, "limit": 100}
    if marker is not None:
        params["marker"] = marker
    resp = requests.get(f"{MAX_API_BASE}/updates", params=params,
                        timeout=_POLL_TIMEOUT + 10)
    resp.raise_for_status()
    return resp.json()


def run_receiver(token: str):
    """Бесконечный цикл приёма. Вызывать в отдельном потоке."""
    marker = None
    logging.info("[MAX] Приёмник запущен")
    while True:
        try:
            data = _fetch_updates(token, marker)
            subscribed = {normalize_channel(c) for c in storage.get_channels(platform="max")}
            for update in data.get("updates", []):
                if _store_update(update, subscribed):
                    logging.info("[MAX] Сохранено сообщение канала")
            marker = data.get("marker", marker)
        except Exception as e:
            logging.warning(f"[MAX] Ошибка приёма ({e}); пауза {_ERROR_BACKOFF}с")
            time.sleep(_ERROR_BACKOFF)
