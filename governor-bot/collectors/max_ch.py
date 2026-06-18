"""Коллектор MAX: читает накопленные сообщения из буфера БД (storage.max_messages).

MAX Bot API работает по push-модели — историю чужого канала не скачать. Поэтому
сбор разделён: приёмник (max_receiver.py) складывает входящие сообщения в БД, а
этот коллектор читает их за нужный период и отдаёт в общем формате дайджеста.
"""
import storage
from collectors.max_common import normalize_channel


def collect_max(channels: list, hours_back: int = 24) -> list:
    if not channels:
        return []
    norm = [normalize_channel(c) for c in channels]
    rows = storage.get_max_messages(norm, hours_back=hours_back)
    items = []
    for row in rows:
        text = row["text"]
        title = text[:100].replace("\n", " ").strip()
        items.append({
            "title": title,
            "url": row.get("url") or "",
            "summary": text[:500],
            "source": f"MAX {row['channel']}",
            "type": "max",
            "published": str(row.get("received_at", "")),
        })
    return items
