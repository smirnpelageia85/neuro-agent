import hashlib
import time
from typing import Any

import aiosqlite


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class ShortTermMemory:
    def __init__(self, db_path: str):
        self._db = db_path

    async def filter_new(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Вернуть только те items, которые ещё не показывались."""
        async with aiosqlite.connect(self._db) as conn:
            result = []
            for item in items:
                h = _hash(item["text"])
                cursor = await conn.execute(
                    "SELECT 1 FROM seen_items WHERE content_hash = ?", (h,)
                )
                if await cursor.fetchone() is None:
                    result.append(item)
        return result

    async def mark_seen(self, items: list[dict[str, Any]]) -> None:
        """Пометить items как показанные."""
        now = time.time()
        async with aiosqlite.connect(self._db) as conn:
            for item in items:
                h = _hash(item["text"])
                await conn.execute(
                    "INSERT OR IGNORE INTO seen_items (content_hash, source, shown_at) VALUES (?, ?, ?)",
                    (h, item.get("source", "unknown"), now),
                )
            await conn.commit()

    async def cleanup_old(self, ttl_days: int = 7) -> None:
        """Удалить записи старше ttl_days дней."""
        cutoff = time.time() - ttl_days * 86400
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute("DELETE FROM seen_items WHERE shown_at < ?", (cutoff,))
            await conn.commit()
