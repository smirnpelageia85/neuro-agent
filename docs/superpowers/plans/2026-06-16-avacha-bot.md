# АВАЧА — Telegram-бот для Губернатора Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a 24/7 cloud-hosted Telegram bot (АВАЧА) that delivers AI-analyzed daily news digests to the Governor of Kamchatka with sentiment monitoring and self-service channel management — demo-ready in 14 days.

**Architecture:** Modular Python app in `governor-bot/`. Independent collectors (RSS, YouTube, Telegram channels, weather) return structured item dicts. `analyzer.py` calls Claude Haiku 4.5 in batches to add sentiment + AI summaries. `digest_builder.py` formats the Telegram message. python-telegram-bot v21's built-in JobQueue fires the digest daily at configured Kamchatka time. All settings in SQLite via `storage.py`. The bot runs as a systemd service on a ~300 руб/мес VPS.

**Tech Stack:** Python 3.10+, python-telegram-bot==21.11.1, anthropic (claude-haiku-4-5), Telethon, feedparser, google-api-python-client, PyYAML, requests, pytz, pytest

---

## File Structure

```
governor-bot/
├── bot.py                   # Entry point: Application, all command handlers, JobQueue
├── config.py                # load_config() + get_config() → reads config.yaml
├── config.yaml              # NOT committed — real secrets
├── config.yaml.example      # Committed — template
├── requirements.txt
├── storage.py               # SQLite: channels, settings, digest history, saved items
├── analyzer.py              # Claude Haiku 4.5: batch sentiment + AI summaries
├── digest_builder.py        # Formats Telegram-ready digest message string
├── collectors/
│   ├── __init__.py          # Empty
│   ├── rss.py               # feedparser: news RSS feeds → list[dict]
│   ├── weather.py           # requests + OpenWeatherMap → dict
│   ├── youtube.py           # google-api-python-client → list[dict]
│   └── telegram_ch.py       # Telethon: public channel posts → list[dict]
├── tests/
│   ├── conftest.py          # temp_db fixture
│   ├── test_storage.py
│   ├── test_rss.py
│   ├── test_weather.py
│   ├── test_youtube.py
│   ├── test_analyzer.py
│   └── test_digest_builder.py
└── deploy/
    ├── avacha.service       # systemd unit for VPS
    └── setup_vps.sh         # One-time VPS bootstrap script
```

All item dicts share this shape (collectors fill what they know):
```python
{
    "title": str,           # заголовок / первые 100 символов поста
    "url": str,             # ссылка на источник
    "summary": str,         # исходный текст (до 500 символов)
    "source": str,          # "РБК", "Telegram @kamchatka24", etc.
    "type": str,            # "federal" | "regional" | "telegram" | "video"
    "published": str,       # ISO datetime строка
    # analyzer.py добавляет:
    "sentiment": str,       # "позитив" | "негатив" | "нейтрально"
    "ai_summary": str,      # 2-3 предложения от Claude
    "priority": str,        # "высокий" | "средний" | "низкий"
}
```

---

### Task 1: Project Setup

**Files:**
- Create: `governor-bot/requirements.txt`
- Create: `governor-bot/config.yaml.example`
- Create: `governor-bot/config.py`
- Create: `governor-bot/collectors/__init__.py`
- Create: `governor-bot/.gitignore`

- [ ] **Step 1: Create governor-bot directory structure**

Run in repo root:
```
mkdir governor-bot
mkdir governor-bot\collectors
mkdir governor-bot\tests
mkdir governor-bot\deploy
```

- [ ] **Step 2: Write requirements.txt**

Create `governor-bot/requirements.txt`:
```
python-telegram-bot==21.11.1
anthropic==0.49.0
telethon==1.39.0
feedparser==6.0.11
google-api-python-client==2.140.0
PyYAML==6.0.2
requests==2.32.3
pytz==2024.2
pytest==8.3.5
pytest-asyncio==0.24.0
```

- [ ] **Step 3: Write config.yaml.example**

Create `governor-bot/config.yaml.example`:
```yaml
telegram:
  bot_token: "YOUR_BOT_TOKEN_FROM_BOTFATHER"
  api_id: 12345678
  api_hash: "YOUR_TELEGRAM_API_HASH_FROM_MY_TELEGRAM_ORG"
  phone: "+79001234567"

claude:
  api_key: "sk-ant-YOUR_ANTHROPIC_API_KEY"

youtube:
  api_key: "YOUR_YOUTUBE_DATA_API_V3_KEY"

weather:
  api_key: "YOUR_OPENWEATHERMAP_API_KEY"

governor:
  name: "Владимир Викторович"

schedule:
  digest_time: "07:00"
  timezone: "Asia/Kamchatka"

rss_feeds:
  - url: "https://www.rbc.ru/rss/news"
    name: "РБК"
    type: "federal"
  - url: "https://tass.ru/rss/v2.xml"
    name: "ТАСС"
    type: "federal"
  - url: "https://kam24.ru/rss.xml"
    name: "Kam24"
    type: "regional"
  - url: "https://www.kamchatka.gov.ru/rss/"
    name: "Правительство Камчатки"
    type: "regional"

youtube_queries:
  - "Камчатка новости"
  - "Петропавловск-Камчатский"
  - "Солодов губернатор Камчатка"

default_channels:
  - "kamchatka24"
  - "kamgov"

admin_chat_ids:
  - 0
```

- [ ] **Step 4: Write config.py**

Create `governor-bot/config.py`:
```python
import yaml

_config = None

def load_config(path: str = "config.yaml") -> dict:
    global _config
    with open(path, "r", encoding="utf-8") as f:
        _config = yaml.safe_load(f)
    return _config

def get_config() -> dict:
    global _config
    if _config is None:
        load_config()
    return _config
```

- [ ] **Step 5: Create empty collectors/__init__.py**

Create `governor-bot/collectors/__init__.py` — empty file.

- [ ] **Step 6: Write .gitignore**

Create `governor-bot/.gitignore`:
```
config.yaml
*.session
avacha.db
logs/
__pycache__/
*.pyc
.env
```

- [ ] **Step 7: Copy config template and install dependencies**

```bash
cd governor-bot
cp config.yaml.example config.yaml
pip install -r requirements.txt
```

Expected: all packages install without errors.

- [ ] **Step 8: Commit**

```bash
git add governor-bot/requirements.txt governor-bot/config.yaml.example governor-bot/config.py governor-bot/collectors/__init__.py governor-bot/.gitignore
git commit -m "feat(avacha): project scaffold — requirements, config, structure"
```

---

### Task 2: Storage Layer

**Files:**
- Create: `governor-bot/storage.py`
- Create: `governor-bot/tests/conftest.py`
- Create: `governor-bot/tests/test_storage.py`

- [ ] **Step 1: Write tests/conftest.py**

Create `governor-bot/tests/conftest.py`:
```python
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import storage

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    return tmp_path / "test.db"
```

- [ ] **Step 2: Write failing tests for storage**

Create `governor-bot/tests/test_storage.py`:
```python
import pytest
import storage

def test_init_db_creates_empty_channel_list(temp_db):
    assert storage.get_channels() == []

def test_add_channel_with_at_prefix(temp_db):
    result = storage.add_channel("@kamchatka24")
    assert result is True
    assert "kamchatka24" in storage.get_channels()

def test_add_channel_without_at_prefix(temp_db):
    storage.add_channel("kamgov")
    assert "kamgov" in storage.get_channels()

def test_add_duplicate_channel_returns_false(temp_db):
    storage.add_channel("@duplicate")
    assert storage.add_channel("@duplicate") is False

def test_remove_channel_returns_true(temp_db):
    storage.add_channel("@to_remove")
    assert storage.remove_channel("@to_remove") is True
    assert "to_remove" not in storage.get_channels()

def test_remove_nonexistent_channel_returns_false(temp_db):
    assert storage.remove_channel("@ghost") is False

def test_settings_set_and_get(temp_db):
    storage.set_setting("digest_time", "08:30")
    assert storage.get_setting("digest_time") == "08:30"

def test_settings_default_value(temp_db):
    assert storage.get_setting("nonexistent", "fallback") == "fallback"

def test_settings_overwrite(temp_db):
    storage.set_setting("key", "old")
    storage.set_setting("key", "new")
    assert storage.get_setting("key") == "new"

def test_save_and_get_saved_item(temp_db):
    storage.add_saved_item("https://example.com/article", "Test Article")
    items = storage.get_saved_items()
    assert len(items) == 1
    assert items[0]["url"] == "https://example.com/article"
    assert items[0]["title"] == "Test Article"

def test_get_unincluded_saved_items(temp_db):
    storage.add_saved_item("https://example.com/1")
    items = storage.get_saved_items(unincluded_only=True)
    assert len(items) == 1

def test_mark_saved_items_included(temp_db):
    storage.add_saved_item("https://example.com/2")
    storage.mark_saved_items_included()
    assert storage.get_saved_items(unincluded_only=True) == []

def test_save_digest(temp_db):
    storage.save_digest("2026-06-16", "Morning digest content here")
    # No exception = pass

def test_get_governor_chat_id_default_none(temp_db):
    assert storage.get_setting("governor_chat_id") is None
```

- [ ] **Step 3: Run tests — expect all to FAIL**

Run from `governor-bot/`:
```bash
pytest tests/test_storage.py -v
```
Expected: ImportError — `storage` module not found.

- [ ] **Step 4: Implement storage.py**

Create `governor-bot/storage.py`:
```python
import sqlite3
from contextlib import contextmanager

DB_PATH = "avacha.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                is_active INTEGER DEFAULT 1,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS digest_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS saved_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT,
                included_in_digest INTEGER DEFAULT 0,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)


def get_setting(key: str, default: str = None) -> str:
    with get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str):
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )


def get_channels() -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username FROM channels WHERE is_active = 1"
        ).fetchall()
        return [r["username"] for r in rows]


def add_channel(username: str) -> bool:
    username = username.lstrip("@")
    try:
        with get_db() as conn:
            conn.execute("INSERT INTO channels (username) VALUES (?)", (username,))
        return True
    except sqlite3.IntegrityError:
        return False


def remove_channel(username: str) -> bool:
    username = username.lstrip("@")
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE channels SET is_active = 0 WHERE username = ? AND is_active = 1",
            (username,)
        )
        return cur.rowcount > 0


def save_digest(date: str, content: str):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO digest_history (date, content) VALUES (?, ?)",
            (date, content)
        )


def add_saved_item(url: str, title: str = None):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO saved_items (url, title) VALUES (?, ?)",
            (url, title)
        )


def get_saved_items(unincluded_only: bool = False) -> list:
    with get_db() as conn:
        if unincluded_only:
            rows = conn.execute(
                "SELECT * FROM saved_items WHERE included_in_digest = 0 ORDER BY saved_at DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM saved_items ORDER BY saved_at DESC LIMIT 20"
            ).fetchall()
        return [dict(r) for r in rows]


def mark_saved_items_included():
    with get_db() as conn:
        conn.execute("UPDATE saved_items SET included_in_digest = 1 WHERE included_in_digest = 0")
```

- [ ] **Step 5: Run tests — expect all to PASS**

```bash
pytest tests/test_storage.py -v
```
Expected: 14 passed.

- [ ] **Step 6: Commit**

```bash
git add governor-bot/storage.py governor-bot/tests/conftest.py governor-bot/tests/test_storage.py
git commit -m "feat(avacha): storage layer — SQLite channels, settings, history, saved items"
```

---

### Task 3: RSS Collector

**Files:**
- Create: `governor-bot/collectors/rss.py`
- Create: `governor-bot/tests/test_rss.py`

- [ ] **Step 1: Write failing tests**

Create `governor-bot/tests/test_rss.py`:
```python
import pytest
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from collectors.rss import fetch_rss


def _make_entry(title: str, hours_ago: float = 1.0) -> MagicMock:
    pub_dt = datetime.utcnow() - timedelta(hours=hours_ago)
    entry = MagicMock()
    entry.title = title
    entry.link = f"https://example.com/{title.replace(' ', '-')}"
    entry.get = lambda k, default=None: {
        "title": title,
        "link": entry.link,
        "summary": "Test summary content",
        "published_parsed": pub_dt.timetuple(),
    }.get(k, default)
    return entry


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_returns_recent_items(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Камчатка новость", hours_ago=2)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    assert len(items) >= 1
    assert items[0]["title"] == "Камчатка новость"
    assert "source" in items[0]
    assert "url" in items[0]
    assert "type" in items[0]


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_skips_old_items(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Old News", hours_ago=48)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    assert items == []


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_handles_feed_error_gracefully(mock_parse):
    mock_parse.side_effect = Exception("Connection refused")
    items = fetch_rss(hours_back=24)
    assert items == []


@patch("collectors.rss.feedparser.parse")
def test_fetch_rss_item_has_required_keys(mock_parse):
    mock_feed = MagicMock()
    mock_feed.entries = [_make_entry("Test Item", hours_ago=1)]
    mock_parse.return_value = mock_feed

    items = fetch_rss(hours_back=24)
    required_keys = {"title", "url", "summary", "source", "type", "published"}
    assert required_keys.issubset(set(items[0].keys()))
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_rss.py -v
```
Expected: ImportError — `collectors.rss` not found.

- [ ] **Step 3: Implement collectors/rss.py**

Create `governor-bot/collectors/rss.py`:
```python
import feedparser
from datetime import datetime, timedelta


_DEFAULT_FEEDS = [
    {"url": "https://www.rbc.ru/rss/news", "name": "РБК", "type": "federal"},
    {"url": "https://tass.ru/rss/v2.xml", "name": "ТАСС", "type": "federal"},
    {"url": "https://kam24.ru/rss.xml", "name": "Kam24", "type": "regional"},
    {"url": "https://www.kamchatka.gov.ru/rss/", "name": "Правительство Камчатки", "type": "regional"},
]


def fetch_rss(hours_back: int = 24, feeds: list = None) -> list:
    feeds = feeds or _DEFAULT_FEEDS
    cutoff = datetime.utcnow() - timedelta(hours=hours_back)
    items = []

    for feed_cfg in feeds:
        try:
            feed = feedparser.parse(feed_cfg["url"])
            for entry in feed.entries:
                pub = entry.get("published_parsed") or entry.get("updated_parsed")
                if pub:
                    entry_dt = datetime(*pub[:6])
                    if entry_dt < cutoff:
                        continue
                items.append({
                    "title": entry.get("title", "").strip(),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", "")[:500],
                    "source": feed_cfg["name"],
                    "type": feed_cfg["type"],
                    "published": str(pub) if pub else "",
                })
        except Exception as e:
            print(f"[RSS] Error fetching {feed_cfg['name']}: {e}")

    return items
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_rss.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add governor-bot/collectors/rss.py governor-bot/tests/test_rss.py
git commit -m "feat(avacha): RSS collector — feedparser, date filter, graceful errors"
```

---

### Task 4: Weather Collector

**Files:**
- Create: `governor-bot/collectors/weather.py`
- Create: `governor-bot/tests/test_weather.py`

- [ ] **Step 1: Write failing tests**

Create `governor-bot/tests/test_weather.py`:
```python
import pytest
from unittest.mock import patch, MagicMock
from collectors.weather import fetch_weather


@patch("collectors.weather.requests.get")
def test_fetch_weather_returns_temperature(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "main": {"temp": 8.7},
        "weather": [{"description": "переменная облачность"}],
    }
    mock_get.return_value = mock_resp

    result = fetch_weather("test_key")
    assert result["temp"] == 9
    assert "облач" in result["description"]
    assert result["city"] == "Петропавловск-Камчатский"


@patch("collectors.weather.requests.get")
def test_fetch_weather_rounds_temperature(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "main": {"temp": -3.2},
        "weather": [{"description": "ясно"}],
    }
    mock_get.return_value = mock_resp

    result = fetch_weather("test_key")
    assert result["temp"] == -3


@patch("collectors.weather.requests.get")
def test_fetch_weather_returns_fallback_on_error(mock_get):
    mock_get.side_effect = Exception("Timeout")

    result = fetch_weather("test_key")
    assert result["temp"] is None
    assert result["city"] == "Петропавловск-Камчатский"
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_weather.py -v
```
Expected: ImportError.

- [ ] **Step 3: Implement collectors/weather.py**

Create `governor-bot/collectors/weather.py`:
```python
import requests


def fetch_weather(api_key: str, city: str = "Petropavlovsk-Kamchatsky") -> dict:
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": api_key, "units": "metric", "lang": "ru"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "temp": round(data["main"]["temp"]),
            "description": data["weather"][0]["description"],
            "city": "Петропавловск-Камчатский",
        }
    except Exception as e:
        print(f"[Weather] Error: {e}")
        return {"temp": None, "description": "данные недоступны", "city": "Петропавловск-Камчатский"}
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_weather.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add governor-bot/collectors/weather.py governor-bot/tests/test_weather.py
git commit -m "feat(avacha): weather collector — OpenWeatherMap, Petropavlovsk"
```

---

### Task 5: YouTube Collector

**Files:**
- Create: `governor-bot/collectors/youtube.py`
- Create: `governor-bot/tests/test_youtube.py`

- [ ] **Step 1: Write failing tests**

Create `governor-bot/tests/test_youtube.py`:
```python
import pytest
from unittest.mock import patch, MagicMock
from collectors.youtube import fetch_youtube


def _mock_yt_response():
    return {
        "items": [
            {
                "id": {"videoId": "abc123"},
                "snippet": {
                    "title": "Камчатка — репортаж",
                    "description": "Свежий репортаж о Камчатке",
                    "channelTitle": "Россия 1",
                    "publishedAt": "2026-06-16T05:00:00Z",
                },
            }
        ]
    }


@patch("collectors.youtube.build")
def test_fetch_youtube_returns_videos(mock_build):
    mock_service = MagicMock()
    mock_build.return_value = mock_service
    mock_service.search().list().execute.return_value = _mock_yt_response()

    items = fetch_youtube("test_key", hours_back=24)
    assert len(items) >= 1
    assert items[0]["title"] == "Камчатка — репортаж"
    assert "youtube.com/watch" in items[0]["url"]
    assert items[0]["type"] == "video"


@patch("collectors.youtube.build")
def test_fetch_youtube_handles_api_error(mock_build):
    mock_build.side_effect = Exception("Quota exceeded")
    items = fetch_youtube("test_key")
    assert items == []
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_youtube.py -v
```
Expected: ImportError.

- [ ] **Step 3: Implement collectors/youtube.py**

Create `governor-bot/collectors/youtube.py`:
```python
from datetime import datetime, timedelta
from googleapiclient.discovery import build


_QUERIES = [
    "Камчатка новости",
    "Петропавловск-Камчатский",
    "Солодов губернатор Камчатка",
]


def fetch_youtube(api_key: str, hours_back: int = 24, queries: list = None) -> list:
    queries = queries or _QUERIES
    try:
        youtube = build("youtube", "v3", developerKey=api_key)
        published_after = (datetime.utcnow() - timedelta(hours=hours_back)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        items = []
        seen_ids = set()

        for query in queries:
            try:
                response = (
                    youtube.search()
                    .list(
                        part="snippet",
                        q=query,
                        type="video",
                        publishedAfter=published_after,
                        order="date",
                        maxResults=5,
                        relevanceLanguage="ru",
                    )
                    .execute()
                )
                for item in response.get("items", []):
                    video_id = item["id"]["videoId"]
                    if video_id in seen_ids:
                        continue
                    seen_ids.add(video_id)
                    snippet = item["snippet"]
                    items.append({
                        "title": snippet["title"],
                        "url": f"https://youtube.com/watch?v={video_id}",
                        "summary": snippet.get("description", "")[:300],
                        "source": f"YouTube · {snippet['channelTitle']}",
                        "type": "video",
                        "published": snippet["publishedAt"],
                    })
            except Exception as e:
                print(f"[YouTube] Query '{query}' error: {e}")

        return items
    except Exception as e:
        print(f"[YouTube] Collector error: {e}")
        return []
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_youtube.py -v
```
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add governor-bot/collectors/youtube.py governor-bot/tests/test_youtube.py
git commit -m "feat(avacha): YouTube collector — Data API v3, dedup, error handling"
```

---

### Task 6: Telegram Channels Collector

**Files:**
- Create: `governor-bot/collectors/telegram_ch.py`

> **Note on auth:** Telethon requires a one-time phone authentication. After Task 6 implementation, run `python collectors/telegram_ch.py --auth` once to create `avacha_session.session`. Then copy the `.session` file to the VPS. The bot never re-authenticates after that.

- [ ] **Step 1: Implement collectors/telegram_ch.py**

Create `governor-bot/collectors/telegram_ch.py`:
```python
import asyncio
from datetime import datetime, timedelta, timezone


def collect_telegram(api_id: int, api_hash: str, phone: str,
                     channels: list, hours_back: int = 24) -> list:
    if not channels:
        return []
    try:
        return asyncio.run(_fetch_channels(api_id, api_hash, channels, hours_back))
    except Exception as e:
        print(f"[Telegram] Collector error: {e}")
        return []


async def _fetch_channels(api_id: int, api_hash: str,
                          channels: list, hours_back: int) -> list:
    from telethon import TelegramClient
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    items = []

    async with TelegramClient("avacha_session", api_id, api_hash) as client:
        for channel in channels:
            try:
                entity = await client.get_entity(f"@{channel}")
                async for msg in client.iter_messages(entity, limit=50):
                    if msg.date < cutoff:
                        break
                    if msg.text and len(msg.text.strip()) > 20:
                        title = msg.text[:100].replace("\n", " ").strip()
                        items.append({
                            "title": title,
                            "url": f"https://t.me/{channel}/{msg.id}",
                            "summary": msg.text[:500],
                            "source": f"Telegram @{channel}",
                            "type": "telegram",
                            "published": str(msg.date),
                        })
            except Exception as e:
                print(f"[Telegram] Channel @{channel} error: {e}")

    return items


if __name__ == "__main__":
    import sys
    if "--auth" in sys.argv:
        from config import load_config
        cfg = load_config()
        from telethon.sync import TelegramClient
        with TelegramClient("avacha_session", cfg["telegram"]["api_id"],
                            cfg["telegram"]["api_hash"]) as client:
            client.start(phone=cfg["telegram"]["phone"])
            print("✅ Аутентификация прошла успешно. Файл avacha_session.session создан.")
```

- [ ] **Step 2: Run one-time Telethon authentication**

Run from `governor-bot/`:
```bash
python collectors/telegram_ch.py --auth
```
Enter the SMS code when prompted. Expected: `✅ Аутентификация прошла успешно.`

This creates `avacha_session.session` — do NOT commit this file (already in .gitignore).

- [ ] **Step 3: Commit**

```bash
git add governor-bot/collectors/telegram_ch.py
git commit -m "feat(avacha): Telegram channels collector via Telethon MTProto"
```

---

### Task 7: AI Analyzer

**Files:**
- Create: `governor-bot/analyzer.py`
- Create: `governor-bot/tests/test_analyzer.py`

- [ ] **Step 1: Write failing tests**

Create `governor-bot/tests/test_analyzer.py`:
```python
import pytest
from unittest.mock import patch, MagicMock
import json
from analyzer import analyze_items, calculate_reputation

_SAMPLE_ITEMS = [
    {"title": "Туристический поток вырос на 23%", "summary": "Рекорд летнего сезона", "source": "Kam24"},
    {"title": "Жалобы на ЖКХ в Елизово", "summary": "Жители недовольны отоплением", "source": "ТАСС"},
]

_MOCK_CLAUDE_RESPONSE = json.dumps([
    {"num": 1, "sentiment": "позитив", "summary": "Туристический поток на Камчатке достиг рекорда.", "priority": "средний"},
    {"num": 2, "sentiment": "негатив", "summary": "Жители Елизово жалуются на проблемы с ЖКХ.", "priority": "высокий"},
])


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_adds_sentiment(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.return_value.content = [MagicMock(text=_MOCK_CLAUDE_RESPONSE)]

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert len(result) == 2
    assert result[0]["sentiment"] == "позитив"
    assert result[1]["sentiment"] == "негатив"


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_adds_ai_summary(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.return_value.content = [MagicMock(text=_MOCK_CLAUDE_RESPONSE)]

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert "ai_summary" in result[0]
    assert len(result[0]["ai_summary"]) > 0


@patch("analyzer.anthropic.Anthropic")
def test_analyze_items_fallback_on_api_error(mock_anthropic_class):
    mock_client = MagicMock()
    mock_anthropic_class.return_value = mock_client
    mock_client.messages.create.side_effect = Exception("API unavailable")

    result = analyze_items(_SAMPLE_ITEMS, "test_key", "Владимир Викторович")
    assert len(result) == 2
    assert result[0]["sentiment"] == "нейтрально"
    assert result[0]["ai_summary"] == _SAMPLE_ITEMS[0]["summary"][:200]


def test_analyze_items_empty_list():
    result = analyze_items([], "test_key", "Владимир Викторович")
    assert result == []


def test_calculate_reputation_score():
    items = [
        {"sentiment": "позитив"},
        {"sentiment": "позитив"},
        {"sentiment": "позитив"},
        {"sentiment": "негатив"},
    ]
    rep = calculate_reputation(items)
    assert rep["score"] == 75
    assert rep["positive"] == 3
    assert rep["negative"] == 1


def test_calculate_reputation_empty():
    rep = calculate_reputation([])
    assert rep["score"] == 50
    assert rep["total"] == 0
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_analyzer.py -v
```
Expected: ImportError — `analyzer` not found.

- [ ] **Step 3: Implement analyzer.py**

Create `governor-bot/analyzer.py`:
```python
import json
import anthropic

_BATCH_SIZE = 10


def analyze_items(items: list, api_key: str, governor_name: str) -> list:
    if not items:
        return []

    client = anthropic.Anthropic(api_key=api_key)
    analyzed = []

    for i in range(0, len(items), _BATCH_SIZE):
        batch = items[i:i + _BATCH_SIZE]
        batch_text = "\n\n".join(
            f"[{j + 1}] ЗАГОЛОВОК: {item['title']}\nТЕКСТ: {item.get('summary', '')[:300]}"
            for j, item in enumerate(batch)
        )
        prompt = (
            f"Проанализируй следующие новости для губернатора Камчатского края ({governor_name}).\n\n"
            f"{batch_text}\n\n"
            "Для каждой новости по номеру дай:\n"
            "1. ТОНАЛЬНОСТЬ: позитив / негатив / нейтрально\n"
            "2. САММАРИ: 2-3 предложения на русском языке\n"
            "3. ПРИОРИТЕТ: высокий / средний / низкий\n\n"
            "Ответь строго в формате JSON-массива:\n"
            '[{"num": 1, "sentiment": "позитив", "summary": "...", "priority": "средний"}, ...]'
        )

        try:
            response = client.messages.create(
                model="claude-haiku-4-5",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text.strip()
            start, end = text.find("["), text.rfind("]") + 1
            results = json.loads(text[start:end]) if start != -1 and end > start else []

            result_map = {r["num"]: r for r in results}
            for j, item in enumerate(batch):
                r = result_map.get(j + 1, {})
                enriched = item.copy()
                enriched["sentiment"] = r.get("sentiment", "нейтрально")
                enriched["ai_summary"] = r.get("summary", item.get("summary", "")[:200])
                enriched["priority"] = r.get("priority", "средний")
                analyzed.append(enriched)
        except Exception as e:
            print(f"[Analyzer] Batch error: {e}")
            for item in batch:
                fallback = item.copy()
                fallback["sentiment"] = "нейтрально"
                fallback["ai_summary"] = item.get("summary", "")[:200]
                fallback["priority"] = "средний"
                analyzed.append(fallback)

    return analyzed


def calculate_reputation(items: list) -> dict:
    if not items:
        return {"positive": 0, "negative": 0, "neutral": 0, "total": 0, "score": 50}

    counts = {"позитив": 0, "негатив": 0, "нейтрально": 0}
    for item in items:
        s = item.get("sentiment", "нейтрально")
        counts[s] = counts.get(s, 0) + 1

    total = sum(counts.values())
    score = round(counts["позитив"] / total * 100) if total > 0 else 50
    return {
        "positive": counts["позитив"],
        "negative": counts["негатив"],
        "neutral": counts["нейтрально"],
        "total": total,
        "score": score,
    }
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_analyzer.py -v
```
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add governor-bot/analyzer.py governor-bot/tests/test_analyzer.py
git commit -m "feat(avacha): Claude Haiku 4.5 analyzer — batch sentiment, AI summaries, reputation"
```

---

### Task 8: Digest Builder

**Files:**
- Create: `governor-bot/digest_builder.py`
- Create: `governor-bot/tests/test_digest_builder.py`

- [ ] **Step 1: Write failing tests**

Create `governor-bot/tests/test_digest_builder.py`:
```python
import pytest
from digest_builder import build_digest

_WEATHER = {"temp": 8, "description": "облачно", "city": "Петропавловск-Камчатский"}
_REPUTATION = {"score": 71, "positive": 30, "negative": 8, "neutral": 5, "total": 43}
_ITEMS = [
    {
        "title": "Туристический поток +23%", "url": "https://kam24.ru/1",
        "summary": "Рекорд сезона", "ai_summary": "Туристический поток на Камчатке вырос на 23%.",
        "sentiment": "позитив", "priority": "средний", "source": "Kam24", "type": "regional",
    },
    {
        "title": "Проблемы с дорогами в Мильково", "url": "https://t.me/ch/1",
        "summary": "Дороги плохие", "ai_summary": "Жители жалуются на состояние дорог в Мильково.",
        "sentiment": "негатив", "priority": "высокий", "source": "Telegram @kamchatka", "type": "telegram",
    },
]


def test_digest_contains_greeting():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "Доброе утро, Владимир Викторович" in text


def test_digest_contains_weather():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "+8°C" in text


def test_digest_contains_reputation_score():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "71%" in text


def test_digest_contains_urgent_section_for_high_priority():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "ТРЕБУЕТ ВНИМАНИЯ" in text
    assert "Проблемы с дорогами" in text


def test_digest_contains_negative_voices_section():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert "ГОЛОС ЖИТЕЛЕЙ" in text


def test_digest_contains_saved_items_section():
    saved = [{"url": "https://example.com/report", "title": "Важный отчёт"}]
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, saved, "Владимир Викторович")
    assert "ОТМЕЧЕНО ЛИЧНО" in text
    assert "Важный отчёт" in text


def test_digest_weather_fallback_when_no_data():
    weather = {"temp": None, "description": "данные недоступны", "city": "Петропавловск-Камчатский"}
    text = build_digest(_ITEMS, weather, _REPUTATION, [], "Владимир Викторович")
    assert "данные недоступны" in text


def test_digest_returns_string():
    text = build_digest(_ITEMS, _WEATHER, _REPUTATION, [], "Владимир Викторович")
    assert isinstance(text, str)
    assert len(text) > 100
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_digest_builder.py -v
```
Expected: ImportError.

- [ ] **Step 3: Implement digest_builder.py**

Create `governor-bot/digest_builder.py`:
```python
from datetime import datetime

_MONTHS_RU = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

_SENTIMENT_EMOJI = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}


def build_digest(items: list, weather: dict, reputation: dict,
                 saved_items: list, governor_name: str) -> str:
    now = datetime.now()
    date_str = f"{now.day} {_MONTHS_RU[now.month]}"

    temp = weather.get("temp")
    if temp is None:
        temp_str = weather.get("description", "данные недоступны")
    else:
        temp_str = f"+{temp}°C" if temp > 0 else f"{temp}°C"

    desc = weather.get("description", "")
    weather_icon = "☁️" if "облач" in desc or "пасмурн" in desc else "🌤️" if "перемен" in desc else "☀️"

    score = reputation.get("score", 0)
    score_emoji = "🟢" if score >= 60 else "🔴" if score < 40 else "⚪"
    sources_count = len(set(i.get("source", "") for i in items))

    urgent = [i for i in items if i.get("priority") == "высокий"]
    regional = [i for i in items if i.get("type") in ("regional", "telegram")]
    federal = [i for i in items if i.get("type") == "federal"]
    world = [i for i in items if i.get("type") == "video"]
    negative = [i for i in items if i.get("sentiment") == "негатив"]

    parts = [
        f"🌅 Доброе утро, {governor_name}.",
        "",
        f"📅 {date_str} · Петропавловск · {temp_str} {weather_icon}",
        f"📊 Репутация края: {score_emoji} {score}% позитив",
        f"📰 За ночь: {len(items)} материалов из {sources_count} источников",
    ]

    if urgent:
        parts += ["", "━━━━━━━━━━━━━━━━", "⚡ ТРЕБУЕТ ВНИМАНИЯ", "━━━━━━━━━━━━━━━━"]
        for i, item in enumerate(urgent[:3], 1):
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{i}️⃣ {emoji} {item['title']}",
                item.get("ai_summary", ""),
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if regional:
        parts += ["", "━━━━━━━━━━━━━━━━", "🏔 КАМЧАТКА", "━━━━━━━━━━━━━━━━"]
        for item in regional[:5]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if federal:
        parts += ["", "━━━━━━━━━━━━━━━━", "🇷🇺 ФЕДЕРАЛЬНАЯ ПОВЕСТКА", "━━━━━━━━━━━━━━━━"]
        for item in federal[:5]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if world:
        parts += ["", "━━━━━━━━━━━━━━━━", "🌐 МИР И БИЗНЕС", "━━━━━━━━━━━━━━━━"]
        for item in world[:3]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if saved_items:
        parts += ["", "━━━━━━━━━━━━━━━━", "⭐ ОТМЕЧЕНО ЛИЧНО", "━━━━━━━━━━━━━━━━"]
        for saved in saved_items:
            title = saved.get("title") or saved["url"]
            parts.append(f"🔖 [{title}]({saved['url']})")

    if negative:
        parts += ["", "━━━━━━━━━━━━━━━━", "💬 ГОЛОС ЖИТЕЛЕЙ", "━━━━━━━━━━━━━━━━", "Топ негативных материалов:"]
        for item in negative[:5]:
            parts += [
                "",
                f"🔴 «{item['title'][:80]}»",
                f"   📌 {item['source']}",
            ]

    parts += ["", "──────────────────", "💬 /тема · /репутация · /добавить · /мои\\_каналы"]

    return "\n".join(parts)
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_digest_builder.py -v
```
Expected: 8 passed.

- [ ] **Step 5: Commit**

```bash
git add governor-bot/digest_builder.py governor-bot/tests/test_digest_builder.py
git commit -m "feat(avacha): digest builder — full Telegram message with all sections"
```

---

### Task 9: Bot Foundation and Digest Generation

**Files:**
- Create: `governor-bot/bot.py`

This is the main entry point. It wires all components together, registers command handlers, and sets up the job queue. No tests for bot.py (requires a live Telegram connection — test manually).

- [ ] **Step 1: Implement bot.py**

Create `governor-bot/bot.py`:
```python
import asyncio
import logging
from datetime import time, datetime
from telegram import Update, BotCommand
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import pytz

import storage
import analyzer
import digest_builder
from config import load_config, get_config
from collectors.rss import fetch_rss
from collectors.weather import fetch_weather
from collectors.youtube import fetch_youtube
from collectors.telegram_ch import collect_telegram

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO
)

_KAMCHATKA_TZ = pytz.timezone("Asia/Kamchatka")


async def _generate_digest() -> str:
    cfg = get_config()
    logging.info("Generating digest...")

    rss_items = fetch_rss()
    weather = fetch_weather(cfg["weather"]["api_key"])
    yt_items = fetch_youtube(cfg["youtube"]["api_key"])

    channels = storage.get_channels()
    tg_items = collect_telegram(
        cfg["telegram"]["api_id"],
        cfg["telegram"]["api_hash"],
        cfg["telegram"]["phone"],
        channels,
    ) if channels else []

    all_items = rss_items + yt_items + tg_items
    logging.info(f"Collected {len(all_items)} items total")

    analyzed = analyzer.analyze_items(all_items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    reputation = analyzer.calculate_reputation(analyzed)
    saved = storage.get_saved_items(unincluded_only=True)

    digest = digest_builder.build_digest(analyzed, weather, reputation, saved, cfg["governor"]["name"])

    storage.save_digest(datetime.now().strftime("%Y-%m-%d"), digest)
    storage.mark_saved_items_included()

    return digest


async def _send_digest_to_governor(bot, chat_id: int):
    await bot.send_message(chat_id=chat_id, text="⏳ Готовлю дайджест...")
    try:
        digest = await _generate_digest()
        # Telegram limit is 4096 chars — split if needed
        chunks = [digest[i:i + 4000] for i in range(0, len(digest), 4000)]
        for chunk in chunks:
            await bot.send_message(chat_id=chat_id, text=chunk, parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        logging.error(f"Digest generation error: {e}")
        await bot.send_message(chat_id=chat_id, text=f"⚠️ Ошибка при формировании дайджеста: {e}")


# ─── Job Queue callbacks ──────────────────────────────────────────────────────

async def _scheduled_digest(context: ContextTypes.DEFAULT_TYPE):
    chat_id = storage.get_setting("governor_chat_id")
    if chat_id:
        await _send_digest_to_governor(context.bot, int(chat_id))


def _schedule_digest(app: Application, time_str: str):
    for job in app.job_queue.get_jobs_by_name("morning_digest"):
        job.schedule_removal()
    hour, minute = map(int, time_str.split(":"))
    app.job_queue.run_daily(
        _scheduled_digest,
        time=time(hour=hour, minute=minute, tzinfo=_KAMCHATKA_TZ),
        name="morning_digest",
    )
    logging.info(f"Digest scheduled at {time_str} Kamchatka time")


# ─── Command handlers ─────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    storage.set_setting("governor_chat_id", str(chat_id))
    await update.message.reply_text(
        "🌋 *АВАЧА* — ваш личный информационный ассистент.\n\n"
        "Каждое утро в настроенное время вы получаете дайджест новостей "
        "с ИИ-анализом тональности и мониторингом настроений жителей.\n\n"
        "Напишите /помощь чтобы увидеть все команды.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    digest_time = storage.get_setting("digest_time", get_config()["schedule"]["digest_time"])
    await update.message.reply_text(
        "🌋 *АВАЧА — команды*\n\n"
        f"📬 Дайджест отправляется каждый день в *{digest_time}* по Камчатке\n\n"
        "*Дайджест:*\n"
        "/утро — получить дайджест прямо сейчас\n"
        "/сейчас — новости за последний час\n"
        "/негатив — только негативные материалы\n\n"
        "*Аналитика:*\n"
        "/тема слово — новости по теме (пример: /тема рыба)\n"
        "/репутация — репутационный счёт края\n\n"
        "*Управление каналами:*\n"
        "/добавить\\_канал @канал — добавить Telegram-канал\n"
        "/удалить\\_канал @канал — убрать канал\n"
        "/мои\\_каналы — список каналов\n\n"
        "*Сохранения:*\n"
        "/добавить ссылка — сохранить материал\n"
        "/сохранённое — список сохранённых\n\n"
        "*Настройки:*\n"
        "/время 08:00 — изменить время дайджеста\n"
        "/время\\_сейчас — показать текущее время",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_morning(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_digest_to_governor(context.bot, update.effective_chat.id)


async def cmd_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Собираю свежие новости за последний час...")
    cfg = get_config()
    items = fetch_rss(hours_back=1) + fetch_youtube(cfg["youtube"]["api_key"], hours_back=1)
    if not items:
        await update.message.reply_text("За последний час новых материалов не найдено.")
        return
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    lines = [f"🕐 *Свежее за последний час* ({len(analyzed)} материалов)\n"]
    for item in analyzed[:10]:
        emoji = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}.get(item.get("sentiment"), "⚪")
        lines.append(f"{emoji} {item['title']}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Использование: /тема слово\nПример: /тема рыба")
        return
    keyword = " ".join(context.args).lower()
    cfg = get_config()
    all_items = fetch_rss() + fetch_youtube(cfg["youtube"]["api_key"])
    matched = [i for i in all_items if keyword in i.get("title", "").lower() or keyword in i.get("summary", "").lower()]
    if not matched:
        await update.message.reply_text(f"По запросу «{keyword}» ничего не найдено за сегодня.")
        return
    analyzed = analyzer.analyze_items(matched, cfg["claude"]["api_key"], cfg["governor"]["name"])
    lines = [f"🔍 *По теме «{keyword}»* ({len(analyzed)} материалов)\n"]
    for item in analyzed[:8]:
        emoji = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}.get(item.get("sentiment"), "⚪")
        lines.append(f"{emoji} {item['title']}\n{item.get('ai_summary', '')}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_reputation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    items = fetch_rss()
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    rep = analyzer.calculate_reputation(analyzed)
    score = rep["score"]
    emoji = "🟢" if score >= 60 else "🔴" if score < 40 else "⚪"
    await update.message.reply_text(
        f"📊 *Репутация Камчатки сегодня*\n\n"
        f"{emoji} *{score}% позитив*\n"
        f"🟢 Позитивных: {rep['positive']}\n"
        f"🔴 Негативных: {rep['negative']}\n"
        f"⚪ Нейтральных: {rep['neutral']}\n"
        f"📰 Всего материалов: {rep['total']}",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_negative(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    items = fetch_rss() + collect_telegram(
        cfg["telegram"]["api_id"], cfg["telegram"]["api_hash"],
        cfg["telegram"]["phone"], storage.get_channels()
    )
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    negative = [i for i in analyzed if i.get("sentiment") == "негатив"]
    if not negative:
        await update.message.reply_text("🟢 Негативных материалов за сегодня не найдено.")
        return
    lines = [f"🔴 *Негативные материалы* ({len(negative)})\n"]
    for item in negative[:10]:
        lines.append(f"🔴 {item['title']}\n{item.get('ai_summary', '')}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Использование: /добавить\\_канал @имя\\_канала")
        return
    username = context.args[0].lstrip("@")
    if storage.add_channel(username):
        await update.message.reply_text(f"✅ Канал @{username} добавлен в мониторинг.")
    else:
        await update.message.reply_text(f"⚠️ Канал @{username} уже есть в списке.")


async def cmd_remove_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Использование: /удалить\\_канал @имя\\_канала")
        return
    username = context.args[0].lstrip("@")
    if storage.remove_channel(username):
        await update.message.reply_text(f"✅ Канал @{username} удалён из мониторинга.")
    else:
        await update.message.reply_text(f"❓ Канал @{username} не найден в вашем списке.")


async def cmd_my_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    channels = storage.get_channels()
    if not channels:
        await update.message.reply_text("Список каналов пуст. Добавьте: /добавить\\_канал @канал")
        return
    lines = ["📡 *Отслеживаемые каналы:*\n"] + [f"• @{ch}" for ch in channels]
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Использование: /добавить ссылка")
        return
    url = context.args[0]
    if not url.startswith("http"):
        await update.message.reply_text("⚠️ Укажите корректную ссылку, начинающуюся с http.")
        return
    title = " ".join(context.args[1:]) if len(context.args) > 1 else None
    storage.add_saved_item(url, title)
    await update.message.reply_text("✅ Материал сохранён — войдёт в следующий дайджест.")


async def cmd_saved(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = storage.get_saved_items()
    if not items:
        await update.message.reply_text("Нет сохранённых материалов.")
        return
    lines = ["🔖 *Сохранённые материалы:*\n"]
    for item in items:
        title = item.get("title") or item["url"]
        status = "✅" if item["included_in_digest"] else "⏳"
        lines.append(f"{status} [{title}]({item['url']})")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_set_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not _valid_time(context.args[0]):
        await update.message.reply_text("Использование: /время HH:MM\nПример: /время 08:30")
        return
    new_time = context.args[0]
    storage.set_setting("digest_time", new_time)
    _schedule_digest(context.application, new_time)
    await update.message.reply_text(f"✅ Время дайджеста изменено на *{new_time}* (время Камчатки).", parse_mode=ParseMode.MARKDOWN)


async def cmd_current_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    t = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])
    await update.message.reply_text(f"⏰ Дайджест отправляется в *{t}* по времени Камчатки.", parse_mode=ParseMode.MARKDOWN)


def _valid_time(s: str) -> bool:
    try:
        h, m = s.split(":")
        return 0 <= int(h) <= 23 and 0 <= int(m) <= 59
    except Exception:
        return False


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    cfg = load_config()
    storage.init_db()

    if not storage.get_channels():
        for ch in cfg.get("default_channels", []):
            storage.add_channel(ch)

    app = Application.builder().token(cfg["telegram"]["bot_token"]).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("помощь", cmd_help))
    app.add_handler(CommandHandler("утро", cmd_morning))
    app.add_handler(CommandHandler("сейчас", cmd_now))
    app.add_handler(CommandHandler("тема", cmd_topic))
    app.add_handler(CommandHandler("репутация", cmd_reputation))
    app.add_handler(CommandHandler("негатив", cmd_negative))
    app.add_handler(CommandHandler("добавить_канал", cmd_add_channel))
    app.add_handler(CommandHandler("удалить_канал", cmd_remove_channel))
    app.add_handler(CommandHandler("мои_каналы", cmd_my_channels))
    app.add_handler(CommandHandler("добавить", cmd_save))
    app.add_handler(CommandHandler("сохранённое", cmd_saved))
    app.add_handler(CommandHandler("время", cmd_set_time))
    app.add_handler(CommandHandler("время_сейчас", cmd_current_time))

    digest_time = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])
    _schedule_digest(app, digest_time)

    logging.info("🌋 АВАЧА запущена. Ожидаю сообщений...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Test bot locally**

Fill in `config.yaml` with real API keys. Run from `governor-bot/`:
```bash
python bot.py
```
Open Telegram, find your bot, send `/start`. Expected: welcome message.
Send `/помощь`. Expected: full command list.
Send `/утро`. Expected: digest with real data (may take 1-3 minutes).

- [ ] **Step 3: Commit**

```bash
git add governor-bot/bot.py
git commit -m "feat(avacha): main bot — all 14 commands, JobQueue scheduler, digest pipeline"
```

---

### Task 10: Run All Tests

- [ ] **Step 1: Run full test suite**

Run from `governor-bot/`:
```bash
pytest tests/ -v
```
Expected: 34+ passed, 0 failed.

- [ ] **Step 2: Fix any failures**

If any test fails, read the error message, fix the issue in the corresponding source file, re-run until all pass.

- [ ] **Step 3: Commit if any fixes were needed**

```bash
git add -p
git commit -m "fix(avacha): test suite fixes"
```

---

### Task 11: VPS Deployment — 24/7 Server

**Files:**
- Create: `governor-bot/deploy/setup_vps.sh`
- Create: `governor-bot/deploy/avacha.service`

> **Goal:** Bot runs automatically 24/7 on a cheap VPS (~300 руб/мес). Restarts itself after crashes. Starts automatically after server reboot.

#### 11a. Create systemd service file

- [ ] **Step 1: Write deploy/avacha.service**

Create `governor-bot/deploy/avacha.service`:
```ini
[Unit]
Description=АВАЧА — Telegram-бот для Губернатора Камчатки
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=avacha
WorkingDirectory=/home/avacha/governor-bot
ExecStart=/home/avacha/venv/bin/python bot.py
Restart=always
RestartSec=15
StandardOutput=journal
StandardError=journal
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

#### 11b. Create setup script

- [ ] **Step 2: Write deploy/setup_vps.sh**

Create `governor-bot/deploy/setup_vps.sh`:
```bash
#!/bin/bash
# Run once on the VPS as root: bash setup_vps.sh
set -e

echo "=== АВАЧА VPS Setup ==="

# 1. Update system
apt-get update && apt-get upgrade -y
apt-get install -y python3.11 python3.11-venv python3.11-dev git

# 2. Create dedicated user
useradd -m -s /bin/bash avacha || echo "User avacha already exists"

# 3. Clone repo
su - avacha -c "git clone https://github.com/YOUR_REPO/neuro-agent.git /home/avacha/repo"
su - avacha -c "cp -r /home/avacha/repo/governor-bot /home/avacha/governor-bot"

# 4. Create virtual environment and install dependencies
su - avacha -c "python3.11 -m venv /home/avacha/venv"
su - avacha -c "/home/avacha/venv/bin/pip install -r /home/avacha/governor-bot/requirements.txt"

# 5. Install systemd service
cp /home/avacha/governor-bot/deploy/avacha.service /etc/systemd/system/avacha.service
systemctl daemon-reload
systemctl enable avacha

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "1. Copy config.yaml to /home/avacha/governor-bot/config.yaml"
echo "2. Copy avacha_session.session to /home/avacha/governor-bot/"
echo "3. Run: systemctl start avacha"
echo "4. Check: systemctl status avacha"
echo "5. Logs: journalctl -u avacha -f"
```

#### 11c. Manual deployment steps

- [ ] **Step 3: Rent VPS**

Go to timeweb.cloud or selectel.ru.  
Create server: Ubuntu 22.04, 1 CPU, 1 GB RAM, ~300–500 руб/мес.  
Get the server IP address and root password.

- [ ] **Step 4: Upload files to VPS**

Run from your local machine (`governor-bot/` directory):
```bash
# Upload the project
scp -r . root@YOUR_VPS_IP:/tmp/governor-bot/

# Upload config and session (secrets — not in git)
scp config.yaml root@YOUR_VPS_IP:/tmp/config.yaml
scp avacha_session.session root@YOUR_VPS_IP:/tmp/avacha_session.session
```

- [ ] **Step 5: Run setup on VPS**

Connect to VPS:
```bash
ssh root@YOUR_VPS_IP
```

Run setup:
```bash
bash /tmp/governor-bot/deploy/setup_vps.sh
```

Copy secrets to the right place:
```bash
cp /tmp/config.yaml /home/avacha/governor-bot/config.yaml
cp /tmp/avacha_session.session /home/avacha/governor-bot/avacha_session.session
chown avacha:avacha /home/avacha/governor-bot/config.yaml
chown avacha:avacha /home/avacha/governor-bot/avacha_session.session
```

- [ ] **Step 6: Start the bot service**

```bash
systemctl start avacha
```

Check status (should show "active (running)"):
```bash
systemctl status avacha
```
Expected output includes: `Active: active (running)`

- [ ] **Step 7: Check live logs**

```bash
journalctl -u avacha -f
```
Expected: `🌋 АВАЧА запущена. Ожидаю сообщений...`

- [ ] **Step 8: Test bot from Telegram**

Open Telegram, send `/start` to the bot. Confirm it responds. The bot is now running 24/7.

- [ ] **Step 9: Test auto-restart**

On VPS:
```bash
kill $(pgrep -f "python bot.py")
sleep 20
systemctl status avacha
```
Expected: bot restarted automatically (RestartSec=15).

- [ ] **Step 10: Test reboot persistence**

```bash
reboot
# Wait 60 seconds, then reconnect
ssh root@YOUR_VPS_IP
systemctl status avacha
```
Expected: bot is running without manual intervention.

- [ ] **Step 11: Commit deploy files**

```bash
git add governor-bot/deploy/
git commit -m "feat(avacha): VPS deployment — systemd 24/7 service, setup script"
```

---

### Task 12: Demo Preparation

- [ ] **Step 1: Send /утро and screenshot the output**

From Telegram, send `/утро` to the bot. Take a screenshot of the formatted digest for the demo.

- [ ] **Step 2: Test all Governor-facing commands**

Test each command, ensure it responds correctly:
- `/помощь` → command list
- `/утро` → full digest
- `/тема рыба` → fish-related news
- `/репутация` → reputation score
- `/негатив` → negative items
- `/добавить_канал @kamchatka24` → confirmation message
- `/мои_каналы` → list with kamchatka24
- `/время 08:00` → time change confirmation
- `/добавить https://example.com Тест` → save confirmation
- `/сохранённое` → shows saved item

- [ ] **Step 3: Verify daily digest arrives at configured time**

Set a near-future time: `/время HH:MM` (5 minutes from now Kamchatka time).  
Wait for digest to arrive automatically.  
Reset to 07:00: `/время 07:00`.

- [ ] **Step 4: Final commit**

```bash
git add governor-bot/
git commit -m "feat(avacha): АВАЧА MVP complete — 14-day demo ready"
```

---

## Summary

| Task | Component | Time |
|------|-----------|------|
| 1 | Project setup | 30 мин |
| 2 | Storage (SQLite) | 45 мин |
| 3 | RSS collector | 30 мин |
| 4 | Weather collector | 20 мин |
| 5 | YouTube collector | 30 мин |
| 6 | Telegram channels (Telethon) | 45 мин |
| 7 | AI Analyzer (Claude Haiku) | 45 мин |
| 8 | Digest builder | 45 мин |
| 9 | Bot (все 14 команд) | 60 мин |
| 10 | All tests pass | 30 мин |
| 11 | VPS 24/7 deployment | 60 мин |
| 12 | Demo preparation | 30 мин |
| **Total** | | **~7–8 часов** |

## API Keys Needed Before Start

| Ключ | Где получить |
|------|-------------|
| Telegram Bot Token | @BotFather в Telegram: `/newbot` |
| Telegram API ID + Hash | my.telegram.org → App |
| Claude API Key | console.anthropic.com → API Keys |
| YouTube Data API v3 | console.cloud.google.com |
| OpenWeatherMap API Key | openweathermap.org/api |
