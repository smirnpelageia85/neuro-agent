"""Коллектор MAX: читает накопленные сообщения из буфера БД (storage.max_messages).

MAX Bot API работает по push-модели — историю чужого канала не скачать. Поэтому
сбор разделён: приёмник (max_receiver.py) складывает входящие сообщения в БД, а
этот коллектор читает их за нужный период и отдаёт в общем формате дайджеста.
"""
import storage


def collect_max(channels: list, hours_back: int = 24) -> list:
    if not channels:
        return []
    rows = storage.get_max_messages(channels, hours_back=hours_back)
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
