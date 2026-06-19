import json
import time
from pathlib import Path

import aiosqlite


class LongTermMemory:
    def __init__(self, db_path: str, profile_path: str = "governor_profile.json"):
        self._db = db_path
        self._profile_path = Path(profile_path)

    def load_profile(self) -> dict:
        if self._profile_path.exists():
            return json.loads(self._profile_path.read_text(encoding="utf-8"))
        return {}

    def update_profile(self, updates: dict) -> None:
        profile = self.load_profile()
        profile.update(updates)
        self._profile_path.write_text(
            json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    async def record_topic(self, topic: str) -> None:
        now = time.time()
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute(
                """
                INSERT INTO topic_counters (topic, count, last_asked)
                VALUES (?, 1, ?)
                ON CONFLICT(topic) DO UPDATE SET
                    count = count + 1,
                    last_asked = excluded.last_asked
                """,
                (topic, now),
            )
            await conn.commit()

    async def top_topics(self, n: int = 5) -> list[str]:
        async with aiosqlite.connect(self._db) as conn:
            cursor = await conn.execute(
                "SELECT topic FROM topic_counters ORDER BY count DESC LIMIT ?", (n,)
            )
            rows = await cursor.fetchall()
        return [row[0] for row in rows]
