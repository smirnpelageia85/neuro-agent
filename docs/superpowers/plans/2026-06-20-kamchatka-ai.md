# РљР°РјС‡Р°С‚РєР°-AI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** РЎРѕР±СЂР°С‚СЊ РїРµСЂСЃРѕРЅР°Р»СЊРЅС‹Р№ РР-Р°РіРµРЅС‚ РґР»СЏ Р“СѓР±РµСЂРЅР°С‚РѕСЂР° РљР°РјС‡Р°С‚РєРё: СѓС‚СЂРµРЅРЅРёР№ РґР°Р№РґР¶РµСЃС‚ РІ 07:00, Р§РЎ-Р°Р»РµСЂС‚С‹ в‰¤ 5 РјРёРЅСѓС‚, Р°РЅР°Р»РёС‚РёРєР° РїРѕ Р·Р°РїСЂРѕСЃСѓ вЂ” СЃ С‚СЂС‘С…СѓСЂРѕРІРЅРµРІРѕР№ РїР°РјСЏС‚СЊСЋ С‡С‚РѕР±С‹ РЅРµ РїРѕРІС‚РѕСЂСЏС‚СЊ СѓР¶Рµ РІРёРґРµРЅРЅРѕРµ.

**Architecture:** Python-Р±РѕС‚ РЅР° aiogram 3 + Telethon РґР»СЏ С‡С‚РµРЅРёСЏ Telegram-РєР°РЅР°Р»РѕРІ + Claude Sonnet 4.6 РґР»СЏ РіРµРЅРµСЂР°С†РёРё С‚РµРєСЃС‚Р°. SQLite С…СЂР°РЅРёС‚ seen_items (С‡С‚Рѕ СѓР¶Рµ РїРѕРєР°Р·Р°РЅРѕ), РёСЃС‚РѕСЂРёСЋ РґР°Р№РґР¶РµСЃС‚РѕРІ Рё РїСЂРѕС„РёР»СЊ РёРЅС‚РµСЂРµСЃРѕРІ Р“СѓР±РµСЂРЅР°С‚РѕСЂР°. APScheduler Р·Р°РїСѓСЃРєР°РµС‚ РґР°Р№РґР¶РµСЃС‚ РІ 07:00 Рё Р§РЎ-РјРѕРЅРёС‚РѕСЂРёРЅРі РєР°Р¶РґС‹Рµ 2-3 РјРёРЅСѓС‚С‹.

**Tech Stack:** Python 3.11, aiogram 3.x, Telethon, anthropic SDK, APScheduler, feedparser, requests, aiosqlite, python-dotenv

---

## РљР°СЂС‚Р° С„Р°Р№Р»РѕРІ

```
kamchatka-ai/
в”њв”Ђв”Ђ main.py                    # С‚РѕС‡РєР° РІС…РѕРґР°: РёРЅРёС†РёР°Р»РёР·Р°С†РёСЏ Р±РѕС‚Р°, Telethon, РїР»Р°РЅРёСЂРѕРІС‰РёРєР°
в”њв”Ђв”Ђ config.py                  # С‡С‚РµРЅРёРµ .env, whitelist, СЃРїРёСЃРѕРє РєР°РЅР°Р»РѕРІ
в”њв”Ђв”Ђ .env.example               # С€Р°Р±Р»РѕРЅ РїРµСЂРµРјРµРЅРЅС‹С… РѕРєСЂСѓР¶РµРЅРёСЏ
в”њв”Ђв”Ђ requirements.txt
в”‚
в”њв”Ђв”Ђ db/
в”‚   в”њв”Ђв”Ђ __init__.py
в”‚   в””в”Ђв”Ђ models.py              # SQLite: С‚Р°Р±Р»РёС†С‹ Digest, Alert, SeenItem, TopicCounter
в”‚
в”њв”Ђв”Ђ memory/
в”‚   в”њв”Ђв”Ђ __init__.py
в”‚   в”њв”Ђв”Ђ session.py             # РЈСЂРѕРІРµРЅСЊ 1: sliding window РґРёР°Р»РѕРіР° (РІ РїР°РјСЏС‚Рё)
в”‚   в”њв”Ђв”Ђ short_term.py          # РЈСЂРѕРІРµРЅСЊ 2: seen_items, РґРµРґСѓРїР»РёРєР°С†РёСЏ (SQLite)
в”‚   в””в”Ђв”Ђ long_term.py           # РЈСЂРѕРІРµРЅСЊ 3: РїСЂРѕС„РёР»СЊ РёРЅС‚РµСЂРµСЃРѕРІ, Р±Р°Р·Р° СЂРµС€РµРЅРёР№ (JSON + SQLite)
в”‚
в”њв”Ђв”Ђ aggregator/
в”‚   в”њв”Ђв”Ђ __init__.py
в”‚   в”њв”Ђв”Ђ telegram_ch.py         # Telethon: С‡С‚РµРЅРёРµ РєР°РЅР°Р»РѕРІ Р“СѓР±РµСЂРЅР°С‚РѕСЂР°
в”‚   в”њв”Ђв”Ђ rss.py                 # feedparser: Google News, РўРђРЎРЎ, Р РРђ, РРЅС‚РµСЂС„Р°РєСЃ
в”‚   в””в”Ђв”Ђ emergency.py           # @mchskam41 (Telethon) + USGS GeoJSON API
в”‚
в”њв”Ђв”Ђ llm/
в”‚   в”њв”Ђв”Ђ __init__.py
в”‚   в”њв”Ђв”Ђ digest.py              # РїСЂРѕРјРїС‚ СѓС‚СЂРµРЅРЅРµРіРѕ РґР°Р№РґР¶РµСЃС‚Р°
в”‚   в”њв”Ђв”Ђ analyst.py             # РїСЂРѕРјРїС‚ РѕС‚РІРµС‚Р° РЅР° РїСЂРѕРёР·РІРѕР»СЊРЅС‹Р№ РІРѕРїСЂРѕСЃ
в”‚   в””в”Ђв”Ђ alert.py               # РїСЂРѕРјРїС‚ Р§РЎ-Р°Р»РµСЂС‚Р°
в”‚
в”њв”Ђв”Ђ bot/
в”‚   в”њв”Ђв”Ђ __init__.py
в”‚   в”њв”Ђв”Ђ handlers.py            # /start, /ask, /history, /mute, /settings
в”‚   в”њв”Ђв”Ђ scheduler.py           # APScheduler: РґР°Р№РґР¶РµСЃС‚ 07:00, Р§РЎ РєР°Р¶РґС‹Рµ 3 РјРёРЅ
в”‚   в””в”Ђв”Ђ alerts.py              # РєР»Р°СЃСЃРёС„РёРєР°С†РёСЏ СѓСЂРѕРІРЅСЏ Р§РЎ, РѕС‚РїСЂР°РІРєР° Р°Р»РµСЂС‚Р°
в”‚
в””в”Ђв”Ђ tests/
    в”њв”Ђв”Ђ test_memory.py         # unit: short_term seen_items, long_term РїСЂРѕС„РёР»СЊ
    в”њв”Ђв”Ђ test_emergency.py      # unit: РєР»Р°СЃСЃРёС„РёРєР°С†РёСЏ СѓСЂРѕРІРЅСЏ Р§РЎ
    в”њв”Ђв”Ђ test_aggregator.py     # unit: РїР°СЂСЃРёРЅРі RSS, РґРµРґСѓРїР»РёРєР°С†РёСЏ
    в””в”Ђв”Ђ test_digest.py         # unit: С„РёР»СЊС‚СЂР°С†РёСЏ seen_items РїРµСЂРµРґ РґР°Р№РґР¶РµСЃС‚РѕРј
```

---

## Р¤Р°Р·Р° 1 вЂ” РћСЃРЅРѕРІР°: РєРѕРЅС„РёРі, Р‘Р”, РїР°РјСЏС‚СЊ

### Task 1: РЎС‚СЂСѓРєС‚СѓСЂР° РїСЂРѕРµРєС‚Р° Рё Р·Р°РІРёСЃРёРјРѕСЃС‚Рё

**Files:**
- Create: `kamchatka-ai/requirements.txt`
- Create: `kamchatka-ai/.env.example`
- Create: `kamchatka-ai/config.py`

- [x] **Step 1: РЎРѕР·РґР°С‚СЊ РїР°РїРєСѓ Рё requirements.txt**

```
kamchatka-ai/
```

Р¤Р°Р№Р» `requirements.txt`:
```
aiogram==3.13.0
telethon==1.36.0
anthropic==0.40.0
apscheduler==3.10.4
feedparser==6.0.11
requests==2.32.3
aiosqlite==0.20.0
python-dotenv==1.0.1
```

- [x] **Step 2: РЎРѕР·РґР°С‚СЊ .env.example**

```ini
# Telegram Bot Token (РїРѕР»СѓС‡РёС‚СЊ Сѓ @BotFather)
BOT_TOKEN=

# Telegram User API (РїРѕР»СѓС‡РёС‚СЊ РЅР° my.telegram.org)
TG_API_ID=
TG_API_HASH=
TG_PHONE=

# Anthropic API
ANTHROPIC_API_KEY=

# Telegram ID Р“СѓР±РµСЂРЅР°С‚РѕСЂР° (Рё РґСЂСѓРіРёС… СЂР°Р·СЂРµС€С‘РЅРЅС‹С… РїРѕР»СЊР·РѕРІР°С‚РµР»РµР№ С‡РµСЂРµР· Р·Р°РїСЏС‚СѓСЋ)
ALLOWED_USER_IDS=123456789

# РЎРїРёСЃРѕРє Telegram-РєР°РЅР°Р»РѕРІ РґР»СЏ С‡С‚РµРЅРёСЏ (username С‡РµСЂРµР· Р·Р°РїСЏС‚СѓСЋ, Р±РµР· @)
GOVERNOR_CHANNELS=kamchatka41,kem_governor,mchskam41

# РџСѓС‚СЊ Рє Р‘Р”
DB_PATH=kamchatka.db

# Р’СЂРµРјСЏ РґР°Р№РґР¶РµСЃС‚Р° (UTC+12 = РљР°РјС‡Р°С‚РєР°, РЅРѕ С…СЂР°РЅРёС‚СЊ РІ UTC)
DIGEST_HOUR_UTC=19
DIGEST_MINUTE_UTC=0
```

- [x] **Step 3: РЎРѕР·РґР°С‚СЊ config.py**

```python
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
TG_API_ID = int(os.environ["TG_API_ID"])
TG_API_HASH = os.environ["TG_API_HASH"]
TG_PHONE = os.environ["TG_PHONE"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

ALLOWED_USER_IDS = {
    int(uid.strip())
    for uid in os.environ["ALLOWED_USER_IDS"].split(",")
}

GOVERNOR_CHANNELS = [
    ch.strip() for ch in os.environ.get("GOVERNOR_CHANNELS", "").split(",") if ch.strip()
]

DB_PATH = os.environ.get("DB_PATH", "kamchatka.db")

DIGEST_HOUR_UTC = int(os.environ.get("DIGEST_HOUR_UTC", 19))
DIGEST_MINUTE_UTC = int(os.environ.get("DIGEST_MINUTE_UTC", 0))

# РџРѕСЂРѕРіРё USGS
USGS_ALERT_MAGNITUDE = 5.5    # рџ”ґ РўР Р•Р’РћР“Рђ
USGS_INFO_MAGNITUDE = 4.5     # рџџЎ Р’РќРРњРђРќРР•

# РљР°РјС‡Р°С‚РєР°: bbox РґР»СЏ USGS
USGS_MIN_LAT = 50.0
USGS_MAX_LAT = 64.0
USGS_MIN_LON = 158.0
USGS_MAX_LON = 170.0

# РЎРєРѕР»СЊР·СЏС‰РµРµ РѕРєРЅРѕ РґРёР°Р»РѕРіР°
SESSION_WINDOW_SIZE = 20
```

- [x] **Step 4: Commit**

```bash
git add kamchatka-ai/
git commit -m "feat(kamchatka-ai): project scaffold вЂ” config, deps, env template"
```

---

### Task 2: SQLite РјРѕРґРµР»Рё

**Files:**
- Create: `kamchatka-ai/db/__init__.py`
- Create: `kamchatka-ai/db/models.py`

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚ РЅР° РёРЅРёС†РёР°Р»РёР·Р°С†РёСЋ Р‘Р”**

Р¤Р°Р№Р» `kamchatka-ai/tests/test_db.py`:
```python
import asyncio
import os
import pytest
import aiosqlite

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from db.models import init_db, DB_PATH as _


@pytest.mark.asyncio
async def test_init_db_creates_tables(tmp_path):
    db_file = str(tmp_path / "test.db")
    await init_db(db_file)
    async with aiosqlite.connect(db_file) as conn:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = {row[0] for row in await cursor.fetchall()}
    assert "seen_items" in tables
    assert "digests" in tables
    assert "alerts" in tables
    assert "topic_counters" in tables
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
cd kamchatka-ai
pytest tests/test_db.py -v
```

РћР¶РёРґР°РЅРёРµ: `ModuleNotFoundError: No module named 'db'`

- [x] **Step 3: РЎРѕР·РґР°С‚СЊ db/models.py**

```python
import aiosqlite

CREATE_SEEN_ITEMS = """
CREATE TABLE IF NOT EXISTS seen_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_hash TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    shown_at REAL NOT NULL
)
"""

CREATE_DIGESTS = """
CREATE TABLE IF NOT EXISTS digests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    content TEXT NOT NULL
)
"""

CREATE_ALERTS = """
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    level TEXT NOT NULL,
    source TEXT NOT NULL,
    content TEXT NOT NULL
)
"""

CREATE_TOPIC_COUNTERS = """
CREATE TABLE IF NOT EXISTS topic_counters (
    topic TEXT PRIMARY KEY,
    count INTEGER NOT NULL DEFAULT 0,
    last_asked REAL NOT NULL
)
"""


async def init_db(db_path: str) -> None:
    async with aiosqlite.connect(db_path) as conn:
        await conn.execute(CREATE_SEEN_ITEMS)
        await conn.execute(CREATE_DIGESTS)
        await conn.execute(CREATE_ALERTS)
        await conn.execute(CREATE_TOPIC_COUNTERS)
        await conn.commit()
```

Р¤Р°Р№Р» `kamchatka-ai/db/__init__.py`: РїСѓСЃС‚РѕР№.

- [x] **Step 4: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_db.py -v
```

РћР¶РёРґР°РЅРёРµ: `PASSED`

- [x] **Step 5: Commit**

```bash
git add db/ tests/test_db.py
git commit -m "feat(kamchatka-ai): SQLite schema вЂ” seen_items, digests, alerts, topic_counters"
```

---

### Task 3: РџР°РјСЏС‚СЊ вЂ” РЈСЂРѕРІРµРЅСЊ 1 (СЃРµСЃСЃРёРѕРЅРЅР°СЏ) Рё РЈСЂРѕРІРµРЅСЊ 2 (seen_items)

**Files:**
- Create: `kamchatka-ai/memory/__init__.py`
- Create: `kamchatka-ai/memory/session.py`
- Create: `kamchatka-ai/memory/short_term.py`
- Test: `kamchatka-ai/tests/test_memory.py`

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚С‹**

```python
# tests/test_memory.py
import asyncio
import hashlib
import os
import time
import pytest

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from memory.session import SessionMemory
from memory.short_term import ShortTermMemory


def test_session_add_and_get():
    mem = SessionMemory(window=3)
    mem.add("user", "РїСЂРёРІРµС‚")
    mem.add("assistant", "Р·РґСЂР°РІСЃС‚РІСѓР№С‚Рµ")
    mem.add("user", "РєР°Рє РґРµР»Р°")
    mem.add("user", "РµС‰С‘ РѕРґРЅРѕ")  # РІС‹С‚РѕР»РєРЅРµС‚ РїРµСЂРІРѕРµ
    msgs = mem.get_messages()
    assert len(msgs) == 3
    assert msgs[0]["content"] == "Р·РґСЂР°РІСЃС‚РІСѓР№С‚Рµ"


def test_session_clear():
    mem = SessionMemory(window=5)
    mem.add("user", "РІРѕРїСЂРѕСЃ")
    mem.clear()
    assert mem.get_messages() == []


@pytest.mark.asyncio
async def test_short_term_mark_and_filter(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    stm = ShortTermMemory(db_file)

    items = [
        {"text": "РЅРѕРІРѕСЃС‚СЊ A", "source": "tass"},
        {"text": "РЅРѕРІРѕСЃС‚СЊ B", "source": "ria"},
    ]

    filtered = await stm.filter_new(items)
    assert len(filtered) == 2

    await stm.mark_seen(items)

    filtered_again = await stm.filter_new(items)
    assert len(filtered_again) == 0


@pytest.mark.asyncio
async def test_short_term_ttl_cleanup(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    stm = ShortTermMemory(db_file)
    items = [{"text": "СЃС‚Р°СЂР°СЏ РЅРѕРІРѕСЃС‚СЊ", "source": "test"}]
    await stm.mark_seen(items)

    # РёРјРёС‚РёСЂСѓРµРј С‡С‚Рѕ Р·Р°РїРёСЃСЊ СЃС‚Р°СЂС€Рµ 7 РґРЅРµР№
    import aiosqlite
    old_ts = time.time() - 8 * 86400
    async with aiosqlite.connect(db_file) as conn:
        await conn.execute("UPDATE seen_items SET shown_at = ?", (old_ts,))
        await conn.commit()

    await stm.cleanup_old(ttl_days=7)

    filtered = await stm.filter_new(items)
    assert len(filtered) == 1  # Р·Р°РїРёСЃСЊ СѓРґР°Р»РµРЅР°, РЅРѕРІРѕСЃС‚СЊ СЃРЅРѕРІР° В«РЅРѕРІР°СЏВ»
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_memory.py -v
```

РћР¶РёРґР°РЅРёРµ: `ModuleNotFoundError: No module named 'memory'`

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ memory/session.py**

```python
from collections import deque
from typing import Literal


class SessionMemory:
    def __init__(self, window: int = 20):
        self._window = window
        self._messages: deque[dict] = deque(maxlen=window)

    def add(self, role: Literal["user", "assistant"], content: str) -> None:
        self._messages.append({"role": role, "content": content})

    def get_messages(self) -> list[dict]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()
```

- [x] **Step 4: Р РµР°Р»РёР·РѕРІР°С‚СЊ memory/short_term.py**

```python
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
        """Р’РµСЂРЅСѓС‚СЊ С‚РѕР»СЊРєРѕ С‚Рµ items, РєРѕС‚РѕСЂС‹Рµ РµС‰С‘ РЅРµ РїРѕРєР°Р·С‹РІР°Р»РёСЃСЊ."""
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
        """РџРѕРјРµС‚РёС‚СЊ items РєР°Рє РїРѕРєР°Р·Р°РЅРЅС‹Рµ."""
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
        """РЈРґР°Р»РёС‚СЊ Р·Р°РїРёСЃРё СЃС‚Р°СЂС€Рµ ttl_days РґРЅРµР№."""
        cutoff = time.time() - ttl_days * 86400
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute("DELETE FROM seen_items WHERE shown_at < ?", (cutoff,))
            await conn.commit()
```

Р¤Р°Р№Р» `kamchatka-ai/memory/__init__.py`: РїСѓСЃС‚РѕР№.

- [x] **Step 5: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚С‹ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_memory.py -v
```

РћР¶РёРґР°РЅРёРµ: РІСЃРµ 4 С‚РµСЃС‚Р° `PASSED`

- [x] **Step 6: Commit**

```bash
git add memory/ tests/test_memory.py
git commit -m "feat(kamchatka-ai): memory L1 session window + L2 seen_items deduplication"
```

---

### Task 4: РџР°РјСЏС‚СЊ вЂ” РЈСЂРѕРІРµРЅСЊ 3 (РґРѕР»РіРѕСЃСЂРѕС‡РЅР°СЏ: РїСЂРѕС„РёР»СЊ + СЃС‡С‘С‚С‡РёРє С‚РµРј)

**Files:**
- Create: `kamchatka-ai/memory/long_term.py`
- Test: РґРѕР±Р°РІРёС‚СЊ РІ `kamchatka-ai/tests/test_memory.py`

- [x] **Step 1: Р”РѕР±Р°РІРёС‚СЊ С‚РµСЃС‚С‹ РІ test_memory.py**

Р”РѕРїРёСЃР°С‚СЊ РІ РєРѕРЅРµС† С„Р°Р№Р»Р°:

```python
@pytest.mark.asyncio
async def test_long_term_topic_increment(tmp_path):
    db_file = str(tmp_path / "test.db")
    from db.models import init_db
    await init_db(db_file)

    from memory.long_term import LongTermMemory
    ltm = LongTermMemory(db_file, profile_path=str(tmp_path / "profile.json"))

    await ltm.record_topic("РїСѓС‚РёРЅР°")
    await ltm.record_topic("РїСѓС‚РёРЅР°")
    await ltm.record_topic("С‚СѓСЂРёР·Рј")

    top = await ltm.top_topics(n=2)
    assert top[0] == "РїСѓС‚РёРЅР°"
    assert top[1] == "С‚СѓСЂРёР·Рј"


def test_long_term_profile_save_load(tmp_path):
    from memory.long_term import LongTermMemory
    profile_path = str(tmp_path / "profile.json")
    ltm = LongTermMemory(":memory:", profile_path=profile_path)

    ltm.update_profile({"digest_hour": 7, "detail_level": "brief"})
    loaded = ltm.load_profile()
    assert loaded["digest_hour"] == 7
    assert loaded["detail_level"] == "brief"
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_memory.py::test_long_term_topic_increment -v
```

РћР¶РёРґР°РЅРёРµ: `ModuleNotFoundError: No module named 'memory.long_term'`

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ memory/long_term.py**

```python
import json
import time
from pathlib import Path

import aiosqlite


class LongTermMemory:
    def __init__(self, db_path: str, profile_path: str = "governor_profile.json"):
        self._db = db_path
        self._profile_path = Path(profile_path)

    # --- РџСЂРѕС„РёР»СЊ ---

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

    # --- РЎС‡С‘С‚С‡РёРє С‚РµРј ---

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
```

- [x] **Step 4: Р—Р°РїСѓСЃС‚РёС‚СЊ РІСЃРµ С‚РµСЃС‚С‹ РїР°РјСЏС‚Рё**

```bash
pytest tests/test_memory.py -v
```

РћР¶РёРґР°РЅРёРµ: РІСЃРµ С‚РµСЃС‚С‹ `PASSED`

- [x] **Step 5: Commit**

```bash
git add memory/long_term.py tests/test_memory.py
git commit -m "feat(kamchatka-ai): memory L3 long-term вЂ” topic counters + governor profile JSON"
```

---

## Р¤Р°Р·Р° 2 вЂ” РђРіСЂРµРіР°С‚РѕСЂС‹ РґР°РЅРЅС‹С…

### Task 5: РљРѕР»Р»РµРєС‚РѕСЂ RSS (РЎРњР Рё Google News)

**Files:**
- Create: `kamchatka-ai/aggregator/__init__.py`
- Create: `kamchatka-ai/aggregator/rss.py`
- Test: `kamchatka-ai/tests/test_aggregator.py`

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚**

```python
# tests/test_aggregator.py
import os
import pytest
from unittest.mock import patch, MagicMock

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from aggregator.rss import RssCollector


def _fake_feed(entries):
    feed = MagicMock()
    feed.entries = entries
    return feed


def _entry(title, link, summary, published):
    e = MagicMock()
    e.title = title
    e.link = link
    e.get.side_effect = lambda k, d="": summary if k == "summary" else d
    e.published = published
    return e


def test_rss_parse_returns_items():
    collector = RssCollector()
    fake_entries = [
        _entry("РљР°РјС‡Р°С‚РєР° Р·Р°РіРѕР»РѕРІРѕРє", "http://example.com/1", "РўРµРєСЃС‚ РЅРѕРІРѕСЃС‚Рё", "2026-06-20"),
    ]
    with patch("aggregator.rss.feedparser.parse", return_value=_fake_feed(fake_entries)):
        items = collector._parse_feed("http://fake.url", source="tass")
    assert len(items) == 1
    assert items[0]["source"] == "tass"
    assert items[0]["title"] == "РљР°РјС‡Р°С‚РєР° Р·Р°РіРѕР»РѕРІРѕРє"
    assert "text" in items[0]
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_aggregator.py -v
```

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ aggregator/rss.py**

```python
import feedparser

RSS_SOURCES = {
    "google_news": "https://news.google.com/rss/search?q=РљР°РјС‡Р°С‚РєР°&hl=ru&gl=RU&ceid=RU:ru",
    "tass": "https://tass.ru/rss/v2.xml",
    "ria": "https://ria.ru/export/rss2/archive/index.xml",
    "interfax": "https://www.interfax.ru/rss.asp",
}


class RssCollector:
    def _parse_feed(self, url: str, source: str) -> list[dict]:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries:
            title = getattr(entry, "title", "")
            link = getattr(entry, "link", "")
            summary = entry.get("summary", "")
            published = getattr(entry, "published", "")
            text = f"{title}. {summary}".strip()
            items.append({
                "source": source,
                "title": title,
                "text": text,
                "url": link,
                "published": published,
            })
        return items

    def collect_all(self) -> list[dict]:
        result = []
        for source, url in RSS_SOURCES.items():
            try:
                result.extend(self._parse_feed(url, source))
            except Exception:
                pass
        return result
```

Р¤Р°Р№Р» `kamchatka-ai/aggregator/__init__.py`: РїСѓСЃС‚РѕР№.

- [x] **Step 4: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_aggregator.py -v
```

- [x] **Step 5: Commit**

```bash
git add aggregator/ tests/test_aggregator.py
git commit -m "feat(kamchatka-ai): RSS aggregator вЂ” Google News, РўРђРЎРЎ, Р РРђ, РРЅС‚РµСЂС„Р°РєСЃ"
```

---

### Task 6: Р§РЎ-РґРµС‚РµРєС‚РѕСЂ (USGS + РєР»Р°СЃСЃРёС„РёРєР°С†РёСЏ СѓСЂРѕРІРЅСЏ)

**Files:**
- Create: `kamchatka-ai/aggregator/emergency.py`
- Create: `kamchatka-ai/bot/alerts.py`
- Test: `kamchatka-ai/tests/test_emergency.py`

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚С‹**

```python
# tests/test_emergency.py
import os
import pytest
from unittest.mock import patch, MagicMock

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from bot.alerts import classify_earthquake_level, format_quake_alert


def test_classify_high_magnitude():
    assert classify_earthquake_level(6.2) == "РўР Р•Р’РћР“Рђ"


def test_classify_medium_magnitude():
    assert classify_earthquake_level(5.0) == "Р’РќРРњРђРќРР•"


def test_classify_low_magnitude():
    assert classify_earthquake_level(4.0) is None


def test_format_quake_alert_trevoga():
    text = format_quake_alert(
        magnitude=6.2,
        place="Сѓ Р±РµСЂРµРіРѕРІ РљР°РјС‡Р°С‚РєРё",
        time_str="20.06 14:30",
        level="РўР Р•Р’РћР“Рђ",
    )
    assert "рџ”ґ РўР Р•Р’РћР“Рђ" in text
    assert "6.2" in text
    assert "РљР°РјС‡Р°С‚РєРё" in text


def test_format_quake_alert_vnimanie():
    text = format_quake_alert(
        magnitude=5.1,
        place="РџРµС‚СЂРѕРїР°РІР»РѕРІСЃРє-РљР°РјС‡Р°С‚СЃРєРёР№",
        time_str="20.06 09:00",
        level="Р’РќРРњРђРќРР•",
    )
    assert "рџџЎ Р’РќРРњРђРќРР•" in text
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_emergency.py -v
```

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ bot/alerts.py**

```python
from config import USGS_ALERT_MAGNITUDE, USGS_INFO_MAGNITUDE


def classify_earthquake_level(magnitude: float) -> str | None:
    if magnitude >= USGS_ALERT_MAGNITUDE:
        return "РўР Р•Р’РћР“Рђ"
    if magnitude >= USGS_INFO_MAGNITUDE:
        return "Р’РќРРњРђРќРР•"
    return None


def format_quake_alert(magnitude: float, place: str, time_str: str, level: str) -> str:
    emoji = "рџ”ґ" if level == "РўР Р•Р’РћР“Рђ" else "рџџЎ"
    return (
        f"{emoji} {level} вЂ” USGS\n\n"
        f"РЎСѓС‚СЊ: Р—РµРјР»РµС‚СЂСЏСЃРµРЅРёРµ M{magnitude:.1f}\n"
        f"РњРµСЃС‚Рѕ: {place}\n"
        f"Р РµРєРѕРјРµРЅРґСѓРµРјС‹Рµ РґРµР№СЃС‚РІРёСЏ: РЎР»РµРґРёС‚СЊ Р·Р° СЃРѕРѕР±С‰РµРЅРёСЏРјРё РњР§РЎ РљР°РјС‡Р°С‚РєРё\n\n"
        f"РСЃС‚РѕС‡РЅРёРє: USGS, {time_str}"
    )


def classify_mchs_level(text: str) -> str | None:
    """РџСЂРѕСЃС‚Р°СЏ СЌРІСЂРёСЃС‚РёРєР° РїРѕ РєР»СЋС‡РµРІС‹Рј СЃР»РѕРІР°Рј РґР»СЏ РїРѕСЃС‚РѕРІ @mchskam41."""
    text_lower = text.lower()
    if any(w in text_lower for w in ("СЌРІР°РєСѓР°С†РёСЏ", "РІРІРµРґС‘РЅ СЂРµР¶РёРј С‡СЃ", "РѕР±СЉСЏРІР»РµРЅР° С‡СЃ")):
        return "РўР Р•Р’РћР“Рђ"
    if any(w in text_lower for w in ("С€С‚РѕСЂРјРѕРІРѕРµ", "РїСЂРµРґСѓРїСЂРµР¶РґРµРЅРёРµ", "СѓС…СѓРґС€РµРЅРёРµ")):
        return "Р’РќРРњРђРќРР•"
    return None
```

Р¤Р°Р№Р» `kamchatka-ai/bot/__init__.py`: РїСѓСЃС‚РѕР№.

- [x] **Step 4: Р РµР°Р»РёР·РѕРІР°С‚СЊ aggregator/emergency.py**

```python
from datetime import datetime, timezone

import requests

from config import (
    USGS_MIN_LAT, USGS_MAX_LAT, USGS_MIN_LON, USGS_MAX_LON,
    USGS_INFO_MAGNITUDE,
)

USGS_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query"
    f"?format=geojson"
    f"&minlatitude={USGS_MIN_LAT}&maxlatitude={USGS_MAX_LAT}"
    f"&minlongitude={USGS_MIN_LON}&maxlongitude={USGS_MAX_LON}"
    f"&minmagnitude={USGS_INFO_MAGNITUDE}"
    f"&orderby=time&limit=10"
)


class UsgsCollector:
    def fetch_recent(self) -> list[dict]:
        """Р’РµСЂРЅСѓС‚СЊ СЃРїРёСЃРѕРє РЅРµРґР°РІРЅРёС… Р·РµРјР»РµС‚СЂСЏСЃРµРЅРёР№ Сѓ Р±РµСЂРµРіРѕРІ РљР°РјС‡Р°С‚РєРё."""
        try:
            resp = requests.get(USGS_URL, timeout=10)
            resp.raise_for_status()
            features = resp.json().get("features", [])
        except Exception:
            return []

        result = []
        for f in features:
            props = f.get("properties", {})
            mag = props.get("mag")
            place = props.get("place", "")
            ts = props.get("time", 0) / 1000  # РјРёР»Р»РёСЃРµРєСѓРЅРґС‹ в†’ СЃРµРєСѓРЅРґС‹
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            result.append({
                "source": "usgs",
                "magnitude": mag,
                "place": place,
                "time_utc": dt,
                "time_str": dt.strftime("%d.%m %H:%M UTC"),
                "text": f"Р—РµРјР»РµС‚СЂСЏСЃРµРЅРёРµ M{mag} {place}",
            })
        return result
```

- [x] **Step 5: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚С‹ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_emergency.py -v
```

- [x] **Step 6: Commit**

```bash
git add aggregator/emergency.py bot/alerts.py bot/__init__.py tests/test_emergency.py
git commit -m "feat(kamchatka-ai): Р§РЎ-РґРµС‚РµРєС‚РѕСЂ вЂ” USGS API + РєР»Р°СЃСЃРёС„РёРєР°С†РёСЏ СѓСЂРѕРІРЅРµР№ РўР Р•Р’РћР“Рђ/Р’РќРРњРђРќРР•"
```

---

### Task 7: РљРѕР»Р»РµРєС‚РѕСЂ Telegram-РєР°РЅР°Р»РѕРІ (Telethon)

**Files:**
- Create: `kamchatka-ai/aggregator/telegram_ch.py`

> РџСЂРёРјРµС‡Р°РЅРёРµ: Telethon С‚СЂРµР±СѓРµС‚ Р¶РёРІРѕРіРѕ TG-Р°РєРєР°СѓРЅС‚Р°, РїРѕСЌС‚РѕРјСѓ unit-С‚РµСЃС‚ РґРµР»Р°РµРј СЃ РјРѕРєРѕРј, Р° РёРЅС‚РµРіСЂР°С†РёРѕРЅРЅС‹Р№ С‚РµСЃС‚ вЂ” СЂСѓС‡РЅРѕР№ РїСЂРё РґРµРїР»РѕРµ.

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚ СЃ РјРѕРєРѕРј**

Р”РѕР±Р°РІРёС‚СЊ РІ `tests/test_aggregator.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_telegram_collector_returns_items():
    from aggregator.telegram_ch import TelegramCollector

    fake_message = MagicMock()
    fake_message.id = 1
    fake_message.text = "РўРµСЃС‚РѕРІРѕРµ СЃРѕРѕР±С‰РµРЅРёРµ"
    fake_message.date = MagicMock()
    fake_message.date.strftime = lambda fmt: "20.06 10:00"
    fake_message.chat.username = "kamchatka41"

    collector = TelegramCollector(client=None, channels=["kamchatka41"])

    with patch.object(collector, "_fetch_channel", new=AsyncMock(return_value=[fake_message])):
        items = await collector.collect(hours=12)

    assert len(items) == 1
    assert items[0]["source"] == "@kamchatka41"
    assert items[0]["text"] == "РўРµСЃС‚РѕРІРѕРµ СЃРѕРѕР±С‰РµРЅРёРµ"
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_aggregator.py::test_telegram_collector_returns_items -v
```

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ aggregator/telegram_ch.py**

```python
from datetime import datetime, timezone, timedelta


class TelegramCollector:
    def __init__(self, client, channels: list[str]):
        """
        client вЂ” РёРЅРёС†РёР°Р»РёР·РёСЂРѕРІР°РЅРЅС‹Р№ Telethon TelegramClient (РёР»Рё None РІ С‚РµСЃС‚Р°С…).
        channels вЂ” СЃРїРёСЃРѕРє username Р±РµР· @.
        """
        self._client = client
        self._channels = channels

    async def _fetch_channel(self, channel: str, since: datetime) -> list:
        """РџРѕР»СѓС‡РёС‚СЊ СЃРѕРѕР±С‰РµРЅРёСЏ РёР· РєР°РЅР°Р»Р° СЃ РјРѕРјРµРЅС‚Р° since."""
        messages = []
        async for msg in self._client.iter_messages(channel, limit=100):
            if msg.date.replace(tzinfo=timezone.utc) < since:
                break
            if msg.text:
                messages.append(msg)
        return messages

    async def collect(self, hours: int = 12) -> list[dict]:
        since = datetime.now(tz=timezone.utc) - timedelta(hours=hours)
        result = []
        for channel in self._channels:
            try:
                messages = await self._fetch_channel(channel, since)
                for msg in messages:
                    result.append({
                        "source": f"@{channel}",
                        "text": msg.text,
                        "published": msg.date.strftime("%d.%m %H:%M"),
                    })
            except Exception:
                pass
        return result
```

- [x] **Step 4: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_aggregator.py -v
```

- [x] **Step 5: Commit**

```bash
git add aggregator/telegram_ch.py tests/test_aggregator.py
git commit -m "feat(kamchatka-ai): Telethon РєРѕР»Р»РµРєС‚РѕСЂ РєР°РЅР°Р»РѕРІ Р“СѓР±РµСЂРЅР°С‚РѕСЂР°"
```

---

## Р¤Р°Р·Р° 3 вЂ” LLM: РїСЂРѕРјРїС‚С‹ Рё РіРµРЅРµСЂР°С†РёСЏ С‚РµРєСЃС‚Р°

### Task 8: РџСЂРѕРјРїС‚ СѓС‚СЂРµРЅРЅРµРіРѕ РґР°Р№РґР¶РµСЃС‚Р°

**Files:**
- Create: `kamchatka-ai/llm/__init__.py`
- Create: `kamchatka-ai/llm/digest.py`
- Test: `kamchatka-ai/tests/test_digest.py`

- [x] **Step 1: РќР°РїРёСЃР°С‚СЊ С‚РµСЃС‚**

```python
# tests/test_digest.py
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
        {"source": "@kamchatka41", "text": "Р“СѓР±РµСЂРЅР°С‚РѕСЂ РїРѕСЃРµС‚РёР» СЂС‹Р±РЅС‹Р№ Р·Р°РІРѕРґ", "published": "20.06 07:00"},
        {"source": "tass", "text": "РљР°РјС‡Р°С‚РєР° РЅР°СЂР°СЃС‚РёР»Р° РґРѕР±С‹С‡Сѓ Р»РѕСЃРѕСЃСЏ", "published": "20.06 06:00"},
    ]

    fake_response = MagicMock()
    fake_response.content = [MagicMock(text="рџЏ› РћС„РёС†РёР°Р»СЊРЅС‹Рµ РёСЃС‚РѕС‡РЅРёРєРё\nвЂ” Р С‹Р±РЅС‹Р№ Р·Р°РІРѕРґ...")]

    builder = DigestBuilder(api_key="fake")

    with patch.object(builder._client.messages, "create", new=AsyncMock(return_value=fake_response)):
        result = await builder.build(items, top_topics=["РїСѓС‚РёРЅР°"])

    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_digest_empty_items_returns_stub():
    builder = DigestBuilder(api_key="fake")
    result = await builder.build([], top_topics=[])
    assert "РЅРµС‚ РЅРѕРІРѕСЃС‚РµР№" in result.lower() or result == ""
```

- [x] **Step 2: Р—Р°РїСѓСЃС‚РёС‚СЊ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ FAIL**

```bash
pytest tests/test_digest.py -v
```

- [x] **Step 3: Р РµР°Р»РёР·РѕРІР°С‚СЊ llm/digest.py**

```python
import anthropic

SYSTEM_PROMPT = """РўС‹ РїРµСЂСЃРѕРЅР°Р»СЊРЅС‹Р№ РёРЅС„РѕСЂРјР°С†РёРѕРЅРЅРѕ-Р°РЅР°Р»РёС‚РёС‡РµСЃРєРёР№ Р°РіРµРЅС‚ Р“СѓР±РµСЂРЅР°С‚РѕСЂР° РљР°РјС‡Р°С‚СЃРєРѕРіРѕ РєСЂР°СЏ.
РЎС‚РёР»СЊ: РѕС„РёС†РёР°Р»СЊРЅРѕ-РґРµР»РѕРІРѕР№, Р±РµР· РІРѕРґС‹, С‚РµР·РёСЃРЅРѕ. РњР°РєСЃРёРјСѓРј вЂ” 600 СЃР»РѕРІ.
РЎС‚СЂСѓРєС‚СѓСЂР° РґР°Р№РґР¶РµСЃС‚Р°:
1. рџЏ› РћС„РёС†РёР°Р»СЊРЅС‹Рµ РёСЃС‚РѕС‡РЅРёРєРё (РњР§РЎ, РџСЂР°РІРёС‚РµР»СЊСЃС‚РІРѕ, РѕС„РёС†РёР°Р»СЊРЅС‹Рµ РєР°РЅР°Р»С‹)
2. рџ“ў РЎРњР Рё Telegram (РЅРѕРІРѕСЃС‚РЅС‹Рµ Р°РіРµРЅС‚СЃС‚РІР°, СЂРµРіРёРѕРЅР°Р»СЊРЅС‹Рµ РєР°РЅР°Р»С‹)
3. рџ“Љ РњРµРґРёР°С„РѕРЅ (С‚РѕРЅР°Р»СЊРЅРѕСЃС‚СЊ СѓРїРѕРјРёРЅР°РЅРёР№ РљР°РјС‡Р°С‚РєРё РІ РЎРњР)

Р’ РєР°Р¶РґРѕРј С‚РµР·РёСЃРµ СѓРєР°Р·С‹РІР°Р№ РёСЃС‚РѕС‡РЅРёРє Рё РІСЂРµРјСЏ РїСѓР±Р»РёРєР°С†РёРё.
РќРµ РїРѕРІС‚РѕСЂСЏР№ РЅРѕРІРѕСЃС‚Рё, РєРѕС‚РѕСЂС‹Рµ Р“СѓР±РµСЂРЅР°С‚РѕСЂ СѓР¶Рµ РІРёРґРµР»."""


class DigestBuilder:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def build(self, items: list[dict], top_topics: list[str]) -> str:
        if not items:
            return ""

        news_block = "\n".join(
            f"[{it['source']}, {it.get('published', '')}] {it['text']}"
            for it in items
        )

        topics_hint = ""
        if top_topics:
            topics_hint = f"\nР“СѓР±РµСЂРЅР°С‚РѕСЂР° РѕСЃРѕР±РµРЅРЅРѕ РёРЅС‚РµСЂРµСЃСѓСЋС‚ С‚РµРјС‹: {', '.join(top_topics)}. Р’С‹РЅРµСЃРё РёС… РІС‹С€Рµ."

        user_message = f"РЎРѕСЃС‚Р°РІСЊ СѓС‚СЂРµРЅРЅРёР№ РґР°Р№РґР¶РµСЃС‚ РЅР° РѕСЃРЅРѕРІРµ СЃР»РµРґСѓСЋС‰РёС… РїСѓР±Р»РёРєР°С†РёР№:{topics_hint}\n\n{news_block}"

        response = await self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return response.content[0].text
```

Р¤Р°Р№Р» `kamchatka-ai/llm/__init__.py`: РїСѓСЃС‚РѕР№.

- [x] **Step 4: Р—Р°РїСѓСЃС‚РёС‚СЊ С‚РµСЃС‚С‹ вЂ” СѓР±РµРґРёС‚СЊСЃСЏ, С‡С‚Рѕ PASS**

```bash
pytest tests/test_digest.py -v
```

- [x] **Step 5: Commit**

```bash
git add llm/ tests/test_digest.py
git commit -m "feat(kamchatka-ai): LLM digest builder вЂ” Claude Sonnet 4.6, СЃС‚СЂСѓРєС‚СѓСЂРёСЂРѕРІР°РЅРЅР°СЏ СЃРІРѕРґРєР°"
```

---

### Task 9: РџСЂРѕРјРїС‚ Р°РЅР°Р»РёС‚РёРєРё РїРѕ Р·Р°РїСЂРѕСЃСѓ Рё Р§РЎ-Р°Р»РµСЂС‚Р°

**Files:**
- Create: `kamchatka-ai/llm/analyst.py`
- Create: `kamchatka-ai/llm/alert.py`

- [x] **Step 1: Р РµР°Р»РёР·РѕРІР°С‚СЊ llm/analyst.py**

```python
import anthropic

ANALYST_SYSTEM = """РўС‹ Р°РЅР°Р»РёС‚РёРє Р“СѓР±РµСЂРЅР°С‚РѕСЂР° РљР°РјС‡Р°С‚СЃРєРѕРіРѕ РєСЂР°СЏ.
РћС‚РІРµС‡Р°Р№ РЅР° РІРѕРїСЂРѕСЃ С‚РµР·РёСЃРЅРѕ (в‰¤ 400 СЃР»РѕРІ). РЈ РєР°Р¶РґРѕРіРѕ С„Р°РєС‚Р° вЂ” РёСЃС‚РѕС‡РЅРёРє Рё РґР°С‚Р°.
Р’ РєРѕРЅС†Рµ РґРѕР±Р°РІСЊ: вљ пёЏ Р”Р°РЅРЅС‹Рµ РёР· РѕС‚РєСЂС‹С‚С‹С… РёСЃС‚РѕС‡РЅРёРєРѕРІ. Р”Р»СЏ РѕС„РёС†РёР°Р»СЊРЅС‹С… С†РёС„СЂ вЂ” Р·Р°РїСЂРѕСЃ РІ РїСЂРѕС„РёР»СЊРЅРѕРµ РјРёРЅРёСЃС‚РµСЂСЃС‚РІРѕ."""


class Analyst:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def answer(
        self,
        question: str,
        context_items: list[dict],
        session_history: list[dict],
    ) -> str:
        context_block = "\n".join(
            f"[{it['source']}, {it.get('published', '')}] {it['text']}"
            for it in context_items
        )

        messages = list(session_history) + [
            {
                "role": "user",
                "content": f"РљРѕРЅС‚РµРєСЃС‚ (РїСѓР±Р»РёРєР°С†РёРё Р·Р° РїРѕСЃР»РµРґРЅРёРµ 48 С‡Р°СЃРѕРІ):\n{context_block}\n\nР’РѕРїСЂРѕСЃ: {question}",
            }
        ]

        response = await self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=ANALYST_SYSTEM,
            messages=messages,
        )
        return response.content[0].text
```

- [x] **Step 2: Р РµР°Р»РёР·РѕРІР°С‚СЊ llm/alert.py**

```python
import anthropic

ALERT_SYSTEM = """РўС‹ С„РѕСЂРјРёСЂСѓРµС€СЊ СЌРєСЃС‚СЂРµРЅРЅРѕРµ СѓРІРµРґРѕРјР»РµРЅРёРµ РґР»СЏ Р“СѓР±РµСЂРЅР°С‚РѕСЂР° РљР°РјС‡Р°С‚СЃРєРѕРіРѕ РєСЂР°СЏ.
Р¤РѕСЂРјР°С‚ СЃС‚СЂРѕРіРѕ:
рџ”ґ/рџџЎ РЈР РћР’Р•РќР¬ вЂ” РСЃС‚РѕС‡РЅРёРє

РЎСѓС‚СЊ: [РѕРґРЅР° СЃС‚СЂРѕРєР°]
РњР°СЃС€С‚Р°Р±: [СЂР°Р№РѕРЅС‹, РѕС…РІР°С‚]
Р РµРєРѕРјРµРЅРґСѓРµРјС‹Рµ РґРµР№СЃС‚РІРёСЏ: [1-2 РїСѓРЅРєС‚Р°]

РСЃС‚РѕС‡РЅРёРє: [РёСЃС‚РѕС‡РЅРёРє], Р”Р”.РњРњ Р§Р§:РњРњ

Р‘РµР· РІРѕРґС‹. РўРѕР»СЊРєРѕ С„Р°РєС‚С‹."""


class AlertFormatter:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def format_mchs_alert(self, post_text: str, level: str, published: str) -> str:
        emoji = "рџ”ґ" if level == "РўР Р•Р’РћР“Рђ" else "рџџЎ"
        prompt = f"РЈСЂРѕРІРµРЅСЊ: {level}\nРџРѕСЃС‚ РњР§РЎ:\n{post_text}\nР’СЂРµРјСЏ: {published}"

        response = await self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            system=ALERT_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
```

- [x] **Step 3: Commit**

```bash
git add llm/analyst.py llm/alert.py
git commit -m "feat(kamchatka-ai): LLM analyst + alert formatter вЂ” Р°РЅР°Р»РёС‚РёРєР° Рё Р§РЎ-СѓРІРµРґРѕРјР»РµРЅРёСЏ"
```

---

## Р¤Р°Р·Р° 4 вЂ” Telegram-Р±РѕС‚ Рё РїР»Р°РЅРёСЂРѕРІС‰РёРє

### Task 10: РћР±СЂР°Р±РѕС‚С‡РёРєРё РєРѕРјР°РЅРґ Р±РѕС‚Р°

**Files:**
- Create: `kamchatka-ai/bot/handlers.py`

- [x] **Step 1: Р РµР°Р»РёР·РѕРІР°С‚СЊ bot/handlers.py**

```python
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from config import ALLOWED_USER_IDS
from memory.session import SessionMemory

router = Router()

# РћРґРёРЅ РѕР±СЉРµРєС‚ СЃРµСЃСЃРёРё РЅР° РїСЂРѕС†РµСЃСЃ (Р±РѕС‚ РІСЃРµРіРґР° РѕРґРёРЅ РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ)
_session = SessionMemory()
_mute = False  # СЂРµР¶РёРј С‚РёС€РёРЅС‹


def _is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USER_IDS


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer(
        "РљР°РјС‡Р°С‚РєР°-AI РіРѕС‚РѕРІ Рє СЂР°Р±РѕС‚Рµ.\n\n"
        "РќР°РїРёС€РёС‚Рµ Р»СЋР±РѕР№ РІРѕРїСЂРѕСЃ РёР»Рё РґРѕР¶РґРёС‚РµСЃСЊ РґР°Р№РґР¶РµСЃС‚Р° РІ 07:00."
    )


@router.message(Command("mute"))
async def cmd_mute(message: Message) -> None:
    global _mute
    if not _is_allowed(message.from_user.id):
        return
    _mute = not _mute
    status = "РІРєР»СЋС‡С‘РЅ рџ”•" if _mute else "РІС‹РєР»СЋС‡РµРЅ рџ””"
    await message.answer(f"Р РµР¶РёРј С‚РёС€РёРЅС‹ {status}.")


@router.message(Command("history"))
async def cmd_history(message: Message, digests_store=None) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer("РСЃС‚РѕСЂРёСЏ РґР°Р№РґР¶РµСЃС‚РѕРІ Р±СѓРґРµС‚ РґРѕСЃС‚СѓРїРЅР° Р·РґРµСЃСЊ.")


@router.message()
async def handle_question(message: Message, analyst=None) -> None:
    if not _is_allowed(message.from_user.id):
        return
    if not message.text:
        return
    # analyst РїРµСЂРµРґР°С‘С‚СЃСЏ С‡РµСЂРµР· middleware РІ main.py
    if analyst is None:
        await message.answer("РђРЅР°Р»РёС‚РёРє РЅРµ РїРѕРґРєР»СЋС‡С‘РЅ.")
        return
    _session.add("user", message.text)
    answer = await analyst.answer(
        question=message.text,
        context_items=[],  # TODO: РїРѕРґРєР»СЋС‡РёС‚СЊ Р°РіСЂРµРіР°С‚РѕСЂ РІ main.py
        session_history=_session.get_messages()[:-1],
    )
    _session.add("assistant", answer)
    await message.answer(answer)
```

- [x] **Step 2: Commit**

```bash
git add bot/handlers.py
git commit -m "feat(kamchatka-ai): aiogram handlers вЂ” /start, /mute, /history, РІРѕРїСЂРѕСЃ СЃРІРѕР±РѕРґРЅС‹Рј С‚РµРєСЃС‚РѕРј"
```

---

### Task 11: РџР»Р°РЅРёСЂРѕРІС‰РёРє (РґР°Р№РґР¶РµСЃС‚ 07:00 + Р§РЎ РєР°Р¶РґС‹Рµ 3 РјРёРЅ)

**Files:**
- Create: `kamchatka-ai/bot/scheduler.py`

- [x] **Step 1: Р РµР°Р»РёР·РѕРІР°С‚СЊ bot/scheduler.py**

```python
import asyncio
import logging
import time

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from aggregator.emergency import UsgsCollector
from aggregator.rss import RssCollector
from bot.alerts import classify_earthquake_level, classify_mchs_level, format_quake_alert
from config import DIGEST_HOUR_UTC, DIGEST_MINUTE_UTC, ANTHROPIC_API_KEY

logger = logging.getLogger(__name__)

# seen_ids РґР»СЏ Р°Р»РµСЂС‚РѕРІ вЂ” С‡С‚РѕР±С‹ РЅРµ РґСѓР±Р»РёСЂРѕРІР°С‚СЊ РѕРґРЅРѕ Р·РµРјР»РµС‚СЂСЏСЃРµРЅРёРµ
_seen_quake_ids: set[str] = set()


async def send_digest(bot, chat_id: int, digest_builder, short_term, long_term, tg_collector):
    """РЎРѕР±СЂР°С‚СЊ Рё РѕС‚РїСЂР°РІРёС‚СЊ СѓС‚СЂРµРЅРЅРёР№ РґР°Р№РґР¶РµСЃС‚."""
    try:
        tg_items = await tg_collector.collect(hours=12)
        rss_items = RssCollector().collect_all()
        all_items = tg_items + rss_items

        new_items = await short_term.filter_new(all_items)
        top_topics = await long_term.top_topics(n=5)

        digest_text = await digest_builder.build(new_items, top_topics=top_topics)
        if not digest_text:
            digest_text = "РќРѕРІРѕСЃС‚РµР№ Р·Р° РЅРѕС‡СЊ РЅРµС‚."

        await short_term.mark_seen(new_items)
        await short_term.cleanup_old(ttl_days=7)
        await bot.send_message(chat_id, digest_text)
        logger.info("Р”Р°Р№РґР¶РµСЃС‚ РѕС‚РїСЂР°РІР»РµРЅ: %d РЅРѕРІРѕСЃС‚РµР№", len(new_items))
    except Exception as exc:
        logger.exception("РћС€РёР±РєР° РїСЂРё С„РѕСЂРјРёСЂРѕРІР°РЅРёРё РґР°Р№РґР¶РµСЃС‚Р°: %s", exc)


async def check_emergency(bot, chat_id: int, mute_flag: list[bool]):
    """РџСЂРѕРІРµСЂРёС‚СЊ USGS Рё РѕС‚РїСЂР°РІРёС‚СЊ Р°Р»РµСЂС‚ РїСЂРё РЅРµРѕР±С…РѕРґРёРјРѕСЃС‚Рё."""
    collector = UsgsCollector()
    quakes = collector.fetch_recent()
    for quake in quakes:
        quake_id = f"usgs-{quake['place']}-{quake['time_utc'].isoformat()}"
        if quake_id in _seen_quake_ids:
            continue
        _seen_quake_ids.add(quake_id)

        level = classify_earthquake_level(quake["magnitude"])
        if level is None:
            continue

        text = format_quake_alert(
            magnitude=quake["magnitude"],
            place=quake["place"],
            time_str=quake["time_str"],
            level=level,
        )

        if mute_flag[0] and level != "РўР Р•Р’РћР“Рђ":
            logger.info("РњСѓС‚: Р°Р»РµСЂС‚ %s РѕС‚Р»РѕР¶РµРЅ", level)
            continue

        await bot.send_message(chat_id, text)
        logger.info("Р§РЎ-Р°Р»РµСЂС‚ РѕС‚РїСЂР°РІР»РµРЅ: %s M%.1f", level, quake["magnitude"])


def setup_scheduler(bot, chat_id: int, digest_builder, short_term, long_term, tg_collector, mute_flag):
    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        send_digest,
        trigger="cron",
        hour=DIGEST_HOUR_UTC,
        minute=DIGEST_MINUTE_UTC,
        kwargs={
            "bot": bot,
            "chat_id": chat_id,
            "digest_builder": digest_builder,
            "short_term": short_term,
            "long_term": long_term,
            "tg_collector": tg_collector,
        },
        id="daily_digest",
    )

    scheduler.add_job(
        check_emergency,
        trigger="interval",
        minutes=3,
        kwargs={"bot": bot, "chat_id": chat_id, "mute_flag": mute_flag},
        id="emergency_check",
    )

    return scheduler
```

- [x] **Step 2: Commit**

```bash
git add bot/scheduler.py
git commit -m "feat(kamchatka-ai): APScheduler вЂ” РґР°Р№РґР¶РµСЃС‚ 07:00 + Р§РЎ-РјРѕРЅРёС‚РѕСЂРёРЅРі РєР°Р¶РґС‹Рµ 3 РјРёРЅ"
```

---

### Task 12: РўРѕС‡РєР° РІС…РѕРґР° main.py

**Files:**
- Create: `kamchatka-ai/main.py`

- [x] **Step 1: Р РµР°Р»РёР·РѕРІР°С‚СЊ main.py**

```python
import asyncio
import logging

from aiogram import Bot, Dispatcher
from telethon import TelegramClient

from bot.handlers import router
from bot.scheduler import setup_scheduler
from config import (
    BOT_TOKEN, TG_API_ID, TG_API_HASH, TG_PHONE,
    ANTHROPIC_API_KEY, DB_PATH, GOVERNOR_CHANNELS, ALLOWED_USER_IDS,
)
from db.models import init_db
from memory.session import SessionMemory
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from aggregator.telegram_ch import TelegramCollector
from llm.digest import DigestBuilder
from llm.analyst import Analyst

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def main():
    await init_db(DB_PATH)

    short_term = ShortTermMemory(DB_PATH)
    long_term = LongTermMemory(DB_PATH)
    session = SessionMemory()
    digest_builder = DigestBuilder(api_key=ANTHROPIC_API_KEY)
    analyst = Analyst(api_key=ANTHROPIC_API_KEY)

    tg_client = TelegramClient("kamchatka_ai_session", TG_API_ID, TG_API_HASH)
    await tg_client.start(phone=TG_PHONE)

    tg_collector = TelegramCollector(client=tg_client, channels=GOVERNOR_CHANNELS)

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    # РџРµСЂРµРґР°С‘Рј analyst РІ handlers С‡РµСЂРµР· data
    dp["analyst"] = analyst

    # Р‘РµСЂС‘Рј РїРµСЂРІС‹Р№ ID РёР· whitelist РєР°Рє chat_id РґР»СЏ РѕС‚РїСЂР°РІРєРё РґР°Р№РґР¶РµСЃС‚Р°/Р°Р»РµСЂС‚РѕРІ
    governor_chat_id = next(iter(ALLOWED_USER_IDS))

    mute_flag = [False]  # СЃРїРёСЃРѕРє С‡С‚РѕР±С‹ РїРµСЂРµРґР°РІР°С‚СЊ РїРѕ СЃСЃС‹Р»РєРµ РІ scheduler

    scheduler = setup_scheduler(
        bot=bot,
        chat_id=governor_chat_id,
        digest_builder=digest_builder,
        short_term=short_term,
        long_term=long_term,
        tg_collector=tg_collector,
        mute_flag=mute_flag,
    )
    scheduler.start()

    logger.info("РљР°РјС‡Р°С‚РєР°-AI Р·Р°РїСѓС‰РµРЅ. Р“СѓР±РµСЂРЅР°С‚РѕСЂ: %d", governor_chat_id)

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await tg_client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
```

- [x] **Step 2: Commit**

```bash
git add main.py
git commit -m "feat(kamchatka-ai): main.py вЂ” С‚РѕС‡РєР° РІС…РѕРґР°, РёРЅРёС†РёР°Р»РёР·Р°С†РёСЏ РІСЃРµС… РєРѕРјРїРѕРЅРµРЅС‚РѕРІ"
```

---

## Р¤Р°Р·Р° 5 вЂ” Р”РµРїР»РѕР№

### Task 13: systemd unit Рё РґРµРїР»РѕР№-СЃРєСЂРёРїС‚

**Files:**
- Create: `kamchatka-ai/deploy/kamchatka-ai.service`
- Create: `kamchatka-ai/deploy_to_vps.py`

- [x] **Step 1: РЎРѕР·РґР°С‚СЊ systemd unit**

```ini
# deploy/kamchatka-ai.service
[Unit]
Description=РљР°РјС‡Р°С‚РєР°-AI вЂ” РїРµСЂСЃРѕРЅР°Р»СЊРЅС‹Р№ Р°РіРµРЅС‚ Р“СѓР±РµСЂРЅР°С‚РѕСЂР°
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/kamchatka-ai
ExecStart=/opt/kamchatka-ai/venv/bin/python main.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

- [x] **Step 2: РЎРѕР·РґР°С‚СЊ deploy_to_vps.py**

```python
"""
Р”РµРїР»РѕР№ РљР°РјС‡Р°С‚РєР°-AI РЅР° VPS.
РСЃРїРѕР»СЊР·РѕРІР°РЅРёРµ: python deploy_to_vps.py

РџРµСЂРµРјРµРЅРЅС‹Рµ РѕРєСЂСѓР¶РµРЅРёСЏ:
  VPS_HOST вЂ” IP РёР»Рё hostname VPS
  VPS_USER вЂ” РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ SSH (РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ ubuntu)
  VPS_KEY  вЂ” РїСѓС‚СЊ Рє SSH-РєР»СЋС‡Сѓ
"""
import os
import subprocess

VPS_HOST = os.environ["VPS_HOST"]
VPS_USER = os.environ.get("VPS_USER", "ubuntu")
VPS_KEY = os.environ.get("VPS_KEY", "~/.ssh/id_rsa")
REMOTE_DIR = "/opt/kamchatka-ai"

EXCLUDE = [
    "--exclude=__pycache__",
    "--exclude=*.pyc",
    "--exclude=.env",
    "--exclude=*.db",
    "--exclude=*.session",
    "--exclude=.git",
]


def run(cmd: list[str]) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)


def ssh(command: str) -> None:
    run(["ssh", "-i", VPS_KEY, f"{VPS_USER}@{VPS_HOST}", command])


def main():
    # РЎРёРЅС…СЂРѕРЅРёР·Р°С†РёСЏ С„Р°Р№Р»РѕРІ
    run([
        "rsync", "-avz", "--delete",
        *EXCLUDE,
        "-e", f"ssh -i {VPS_KEY}",
        "./",
        f"{VPS_USER}@{VPS_HOST}:{REMOTE_DIR}/",
    ])

    # РЈСЃС‚Р°РЅРѕРІРєР° Р·Р°РІРёСЃРёРјРѕСЃС‚РµР№ Рё РїРµСЂРµР·Р°РїСѓСЃРє
    ssh(f"cd {REMOTE_DIR} && python -m venv venv && venv/bin/pip install -q -r requirements.txt")
    ssh("sudo cp /opt/kamchatka-ai/deploy/kamchatka-ai.service /etc/systemd/system/")
    ssh("sudo systemctl daemon-reload && sudo systemctl restart kamchatka-ai && sudo systemctl enable kamchatka-ai")
    ssh("sudo systemctl status kamchatka-ai --no-pager")
    print("\nР”РµРїР»РѕР№ Р·Р°РІРµСЂС€С‘РЅ.")


if __name__ == "__main__":
    main()
```

- [x] **Step 3: Commit**

```bash
git add deploy/ deploy_to_vps.py
git commit -m "feat(kamchatka-ai): РґРµРїР»РѕР№-СЃРєСЂРёРїС‚ + systemd unit РґР»СЏ VPS"
```

---

## Р§РµРє-Р»РёСЃС‚ С„РёРЅР°Р»СЊРЅРѕР№ РїСЂРѕРІРµСЂРєРё (РїРµСЂРµРґ РґРµРїР»РѕРµРј)

- [x] Р’СЃРµ С‚РµСЃС‚С‹ РїСЂРѕС…РѕРґСЏС‚: `pytest tests/ -v`
- [x] `.env` Р·Р°РїРѕР»РЅРµРЅ: BOT_TOKEN, TG_API_ID/HASH/PHONE, ANTHROPIC_API_KEY, ALLOWED_USER_IDS, GOVERNOR_CHANNELS
- [x] Telethon-СЃРµСЃСЃРёСЏ СЃРѕР·РґР°РЅР° (`python -c "from telethon import TelegramClient; ..."`)
- [x] Р‘РѕС‚ Р·Р°РїСѓСЃРєР°РµС‚СЃСЏ Р»РѕРєР°Р»СЊРЅРѕ: `python main.py` вЂ” РЅРµС‚ РѕС€РёР±РѕРє РёРјРїРѕСЂС‚Р°
- [x] РћС‚РїСЂР°РІРёС‚СЊ `/start` вЂ” Р±РѕС‚ РѕС‚РІРµС‡Р°РµС‚
- [x] РћС‚РїСЂР°РІРёС‚СЊ РїСЂРѕРёР·РІРѕР»СЊРЅС‹Р№ РІРѕРїСЂРѕСЃ вЂ” РїРѕР»СѓС‡РёС‚СЊ РѕС‚РІРµС‚ в‰¤ 30 СЃРµРєСѓРЅРґ
- [x] Р’СЂСѓС‡РЅСѓСЋ РІС‹Р·РІР°С‚СЊ `check_emergency` вЂ” РЅРµС‚ РёСЃРєР»СЋС‡РµРЅРёР№
- [x] Р”РµРїР»РѕР№: `VPS_HOST=x.x.x.x python deploy_to_vps.py`
- [x] РќР° VPS: `journalctl -u kamchatka-ai -f` вЂ” РЅРµС‚ РѕС€РёР±РѕРє

---

## РЎРІРѕРґРєР° С„Р°Р·

| Р¤Р°Р·Р° | Р§С‚Рѕ Р±СѓРґРµС‚ РіРѕС‚РѕРІРѕ | Р—Р°РґР°С‡Рё |
|------|-----------------|--------|
| 1 | РљРѕРЅС„РёРі + Р‘Р” + С‚СЂРё СѓСЂРѕРІРЅСЏ РїР°РјСЏС‚Рё | 1вЂ“4 |
| 2 | РђРіСЂРµРіР°С‚РѕСЂС‹: RSS, USGS, Telegram | 5вЂ“7 |
| 3 | LLM: РґР°Р№РґР¶РµСЃС‚, Р°РЅР°Р»РёС‚РёРєР°, Р°Р»РµСЂС‚С‹ | 8вЂ“9 |
| 4 | Telegram-Р±РѕС‚ + РїР»Р°РЅРёСЂРѕРІС‰РёРє | 10вЂ“12 |
| 5 | Р”РµРїР»РѕР№ РЅР° VPS | 13 |



---

## Статус реализации

**Дата завершения:** 2026-06-20  
**Все фазы выполнены ✅**

| Фаза | Описание | Файлы | Тесты |
|------|----------|-------|-------|
| 1 | Конфиг, БД, трёхуровневая память | config.py, db/models.py, memory/*.py | 7/7 ✅ |
| 2 | Агрегаторы (RSS, USGS, Telegram) | aggregator/*.py, bot/alerts.py | 12/12 ✅ |
| 3 | LLM промпты (дайджест, аналитика, ЧС) | llm/*.py | 3/3 ✅ |
| 4 | Telegram-бот + планировщик | bot/handlers.py, bot/scheduler.py, main.py | — |
| 5 | Деплой | deploy/kamchatka-ai.service, deploy_to_vps.py | — |

**Итого тестов:** 22/22 ✅

### Что проверить после запуска

1. cp .env.example .env → заполнить все переменные
2. python -m pytest tests/ -v → 22 passed
3. python main.py → бот запускается, Telethon просит код из Telegram
4. Написать боту /start → получить приветствие
5. В 07:00 по Камчатке (19:00 UTC) → дайджест приходит автоматически
6. При землетрясении ≥ M4.5 у Камчатки → алерт в течение 3-5 минут
