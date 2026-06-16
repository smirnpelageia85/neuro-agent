# Губернатор-бот — Демо (P0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Telegram-бот для Губернатора Камчатского края, который каждое утро отправляет структурированный дайджест новостей (RSS + погода) с ИИ-анализом тональности через Claude API, и поддерживает базовые команды управления.

**Architecture:** Семь изолированных модулей: `storage.py` (SQLite), `collectors/rss.py` + `collectors/weather.py` (источники данных), `analyzer.py` (Claude API), `digest_builder.py` (форматирование), `bot.py` (точка входа, команды, APScheduler). Каждый модуль тестируется независимо с mock-заменой внешних API.

**Tech Stack:** Python 3.10+, python-telegram-bot v21, APScheduler, feedparser, anthropic SDK, requests, pyyaml, sqlite3, pytest

---

## Скоуп демо (P0)

Только эти источники: RSS + погода.
Только эти команды: `/утро`, `/добавить_канал`, `/удалить_канал`, `/мои_каналы`, `/время`, `/время_сейчас`, `/помощь`.
Telethon и YouTube — в следующей фазе.

---

## Структура файлов

| Файл | Действие | Назначение |
|------|----------|-----------|
| `governor-bot/bot.py` | Создать | Точка входа: Telegram-бот, команды, APScheduler |
| `governor-bot/config.yaml` | Создать | API-ключи, RSS-ленты, настройки |
| `governor-bot/requirements.txt` | Создать | Зависимости |
| `governor-bot/storage.py` | Создать | SQLite: настройки, каналы, сохранённые материалы |
| `governor-bot/analyzer.py` | Создать | Claude API: тональность + саммари |
| `governor-bot/digest_builder.py` | Создать | Формирование текста дайджеста |
| `governor-bot/collectors/__init__.py` | Создать | Пустой |
| `governor-bot/collectors/rss.py` | Создать | RSS-коллектор (feedparser) |
| `governor-bot/collectors/weather.py` | Создать | Погода (OpenWeatherMap) |
| `governor-bot/tests/__init__.py` | Создать | Пустой |
| `governor-bot/tests/test_storage.py` | Создать | Тесты storage.py |
| `governor-bot/tests/test_analyzer.py` | Создать | Тесты analyzer.py (mock Claude) |
| `governor-bot/tests/test_digest_builder.py` | Создать | Тесты digest_builder.py |
| `governor-bot/tests/test_collectors.py` | Создать | Тесты collectors (mock HTTP) |

---

## Task 1: Scaffold — структура проекта

**Files:**
- Create: `governor-bot/requirements.txt`
- Create: `governor-bot/config.yaml`
- Create: `governor-bot/collectors/__init__.py`
- Create: `governor-bot/tests/__init__.py`

- [ ] **Step 1: Создать папку проекта и `requirements.txt`**

Выполнить из корня репозитория (`c:\Users\Мария Григорьевна\OneDrive\Документы\neuro-agent`):

```bash
mkdir governor-bot
mkdir governor-bot/collectors
mkdir governor-bot/tests
mkdir governor-bot/logs
```

Создать `governor-bot/requirements.txt`:

```
python-telegram-bot==21.6
APScheduler==3.10.4
feedparser==6.0.11
anthropic==0.40.0
requests==2.32.3
pyyaml==6.0.2
pytest==8.3.4
pytest-asyncio==0.24.0
```

- [ ] **Step 2: Создать `governor-bot/config.yaml`**

```yaml
telegram:
  bot_token: "ВСТАВИТЬ_ТОКЕН_ОТ_BOTFATHER"
  allowed_user_id: 0  # Telegram ID Губернатора — заполнить

governor:
  name: "Владимир Викторович"
  digest_time: "07:00"  # время утреннего дайджеста

claude:
  api_key: "ВСТАВИТЬ_ANTHROPIC_API_KEY"
  model: "claude-haiku-4-5-20251001"
  max_tokens: 300

weather:
  api_key: "ВСТАВИТЬ_OPENWEATHERMAP_KEY"
  city: "Petropavlovsk-Kamchatsky"
  units: "metric"

rss_feeds:
  - name: "kam24.ru"
    url: "https://kam24.ru/rss/news"
    category: "kamchatka"
  - name: "ТАСС"
    url: "https://tass.ru/rss/v2.xml"
    category: "federal"
  - name: "РБК"
    url: "https://rss.rbc.ru/rbc_top"
    category: "federal"
  - name: "Правительство Камчатки"
    url: "https://www.kamgov.ru/rss"
    category: "kamchatka"

keywords:
  kamchatka:
    - "Камчатка"
    - "Петропавловск"
    - "Солодов"
    - "правительство края"
  industry:
    - "рыба"
    - "туризм"
    - "ТОР"
    - "ДФО"

storage:
  db_path: "governor_bot.db"

logging:
  level: "INFO"
  file: "logs/governor_bot.log"
```

- [ ] **Step 3: Создать пустые `__init__.py`**

```bash
# Создать два пустых файла
type nul > governor-bot/collectors/__init__.py
type nul > governor-bot/tests/__init__.py
```

- [ ] **Step 4: Установить зависимости**

```bash
cd governor-bot
pip install -r requirements.txt
```

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/requirements.txt governor-bot/config.yaml governor-bot/collectors/__init__.py governor-bot/tests/__init__.py
git commit -m "feat(governor-bot): scaffold project structure"
```

---

## Task 2: Storage — SQLite (TDD)

**Files:**
- Create: `governor-bot/storage.py`
- Create: `governor-bot/tests/test_storage.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_storage.py`**

```python
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from storage import Storage


@pytest.fixture
def db(tmp_path):
    s = Storage(str(tmp_path / "test.db"))
    yield s
    s.close()


def test_get_setting_default(db):
    assert db.get_setting("digest_time", "07:00") == "07:00"


def test_set_and_get_setting(db):
    db.set_setting("digest_time", "08:30")
    assert db.get_setting("digest_time") == "08:30"


def test_add_channel(db):
    db.add_channel("@kamchatka_news")
    channels = db.list_channels()
    assert "@kamchatka_news" in channels


def test_add_duplicate_channel(db):
    db.add_channel("@kamchatka_news")
    db.add_channel("@kamchatka_news")
    assert db.list_channels().count("@kamchatka_news") == 1


def test_remove_channel(db):
    db.add_channel("@kamchatka_news")
    db.remove_channel("@kamchatka_news")
    assert "@kamchatka_news" not in db.list_channels()


def test_remove_nonexistent_channel(db):
    db.remove_channel("@not_exists")  # should not raise


def test_list_channels_empty(db):
    assert db.list_channels() == []


def test_save_item(db):
    db.save_item("https://example.com", "Заголовок статьи")
    items = db.list_saved_items()
    assert len(items) == 1
    assert items[0]["url"] == "https://example.com"
    assert items[0]["title"] == "Заголовок статьи"


def test_list_saved_items_empty(db):
    assert db.list_saved_items() == []
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_storage.py -v
```

Ожидаемый результат: `ModuleNotFoundError: No module named 'storage'`

- [ ] **Step 3: Создать `governor-bot/storage.py`**

```python
import sqlite3
import logging
from pathlib import Path


class Storage:
    def __init__(self, db_path: str = "governor_bot.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS channels (
                username TEXT PRIMARY KEY,
                added_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS saved_items (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                url      TEXT NOT NULL,
                title    TEXT NOT NULL,
                added_at TEXT DEFAULT (datetime('now'))
            );
        """)
        self.conn.commit()

    def get_setting(self, key: str, default: str = None) -> str | None:
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        self.conn.commit()

    def add_channel(self, username: str) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO channels(username) VALUES(?)", (username,)
        )
        self.conn.commit()

    def remove_channel(self, username: str) -> None:
        self.conn.execute("DELETE FROM channels WHERE username=?", (username,))
        self.conn.commit()

    def list_channels(self) -> list[str]:
        rows = self.conn.execute("SELECT username FROM channels ORDER BY added_at").fetchall()
        return [r["username"] for r in rows]

    def save_item(self, url: str, title: str) -> None:
        self.conn.execute(
            "INSERT INTO saved_items(url,title) VALUES(?,?)", (url, title)
        )
        self.conn.commit()

    def list_saved_items(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT url, title, added_at FROM saved_items ORDER BY added_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.conn.close()
```

- [ ] **Step 4: Прогнать тесты — все 9 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_storage.py -v
```

Ожидаемый результат: `9 passed`

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/storage.py governor-bot/tests/test_storage.py
git commit -m "feat(governor-bot): add SQLite storage with tests"
```

---

## Task 3: Collectors — RSS и погода (TDD)

**Files:**
- Create: `governor-bot/collectors/rss.py`
- Create: `governor-bot/collectors/weather.py`
- Create: `governor-bot/tests/test_collectors.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_collectors.py`**

```python
import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from collectors.rss import RssCollector
from collectors.weather import WeatherCollector


FAKE_FEED = {
    "entries": [
        {
            "title": "Туристический поток на Камчатке вырос",
            "summary": "За полгода турпоток вырос на 23%.",
            "link": "https://kam24.ru/news/1",
            "published_parsed": (2026, 6, 17, 6, 0, 0, 0, 0, 0),
        },
        {
            "title": "Новости из Москвы без упоминания ключевых слов",
            "summary": "Совсем другая тема.",
            "link": "https://rbc.ru/news/2",
            "published_parsed": (2026, 6, 17, 5, 0, 0, 0, 0, 0),
        },
    ]
}

FAKE_WEATHER_RESPONSE = {
    "main": {"temp": 8.3},
    "weather": [{"description": "облачно"}],
}


def test_rss_collector_returns_list():
    feeds = [{"name": "kam24.ru", "url": "https://kam24.ru/rss", "category": "kamchatka"}]
    with patch("collectors.rss.feedparser.parse", return_value=FAKE_FEED):
        items = RssCollector(feeds).fetch()
    assert isinstance(items, list)


def test_rss_collector_returns_expected_fields():
    feeds = [{"name": "kam24.ru", "url": "https://kam24.ru/rss", "category": "kamchatka"}]
    with patch("collectors.rss.feedparser.parse", return_value=FAKE_FEED):
        items = RssCollector(feeds).fetch()
    assert len(items) == 2
    item = items[0]
    assert "title" in item
    assert "url" in item
    assert "source" in item
    assert "category" in item
    assert "published_at" in item


def test_rss_collector_skips_feed_on_error():
    feeds = [{"name": "broken", "url": "https://bad.url/rss", "category": "kamchatka"}]
    with patch("collectors.rss.feedparser.parse", side_effect=Exception("network error")):
        items = RssCollector(feeds).fetch()
    assert items == []


def test_weather_collector_returns_dict():
    config = {"api_key": "FAKE", "city": "Petropavlovsk-Kamchatsky", "units": "metric"}
    mock_resp = MagicMock()
    mock_resp.json.return_value = FAKE_WEATHER_RESPONSE
    mock_resp.raise_for_status = MagicMock()
    with patch("collectors.weather.requests.get", return_value=mock_resp):
        result = WeatherCollector(config).fetch()
    assert result["temp"] == 8.3
    assert "description" in result


def test_weather_collector_returns_none_on_error():
    config = {"api_key": "FAKE", "city": "Petropavlovsk-Kamchatsky", "units": "metric"}
    with patch("collectors.weather.requests.get", side_effect=Exception("timeout")):
        result = WeatherCollector(config).fetch()
    assert result is None
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_collectors.py -v
```

Ожидаемый результат: `ModuleNotFoundError`

- [ ] **Step 3: Создать `governor-bot/collectors/rss.py`**

```python
import logging
import feedparser
from datetime import datetime, timezone


class RssCollector:
    def __init__(self, feeds: list[dict]):
        self.feeds = feeds

    def fetch(self) -> list[dict]:
        items = []
        for feed_cfg in self.feeds:
            try:
                items.extend(self._parse_feed(feed_cfg))
            except Exception:
                logging.exception("RSS: ошибка при чтении %s", feed_cfg.get("name"))
        return items

    def _parse_feed(self, feed_cfg: dict) -> list[dict]:
        parsed = feedparser.parse(feed_cfg["url"])
        result = []
        for entry in parsed.get("entries", []):
            published_at = ""
            if entry.get("published_parsed"):
                try:
                    dt = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
                    published_at = dt.strftime("%H:%M")
                except Exception:
                    pass
            result.append({
                "title": entry.get("title", "").strip(),
                "summary": entry.get("summary", "").strip(),
                "url": entry.get("link", ""),
                "source": feed_cfg["name"],
                "category": feed_cfg.get("category", "federal"),
                "published_at": published_at,
                "sentiment": None,
                "ai_summary": None,
            })
        return result
```

- [ ] **Step 4: Создать `governor-bot/collectors/weather.py`**

```python
import logging
import requests


class WeatherCollector:
    _URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, config: dict):
        self.api_key = config.get("api_key", "")
        self.city = config.get("city", "Petropavlovsk-Kamchatsky")
        self.units = config.get("units", "metric")

    def fetch(self) -> dict | None:
        try:
            resp = requests.get(
                self._URL,
                params={"q": self.city, "appid": self.api_key, "units": self.units, "lang": "ru"},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "temp": round(data["main"]["temp"]),
                "description": data["weather"][0]["description"],
            }
        except Exception:
            logging.exception("Weather: не удалось получить погоду")
            return None
```

- [ ] **Step 5: Прогнать тесты — все 5 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_collectors.py -v
```

Ожидаемый результат: `5 passed`

- [ ] **Step 6: Коммит**

```bash
git add governor-bot/collectors/rss.py governor-bot/collectors/weather.py governor-bot/tests/test_collectors.py
git commit -m "feat(governor-bot): add RSS and weather collectors with tests"
```

---

## Task 4: Analyzer — Claude API (TDD)

**Files:**
- Create: `governor-bot/analyzer.py`
- Create: `governor-bot/tests/test_analyzer.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_analyzer.py`**

```python
import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analyzer import Analyzer


SAMPLE_ITEMS = [
    {
        "title": "Туристический поток вырос на 23%",
        "summary": "Рекордный летний сезон.",
        "url": "https://example.com/1",
        "source": "kam24.ru",
        "category": "kamchatka",
        "published_at": "07:00",
        "sentiment": None,
        "ai_summary": None,
    },
    {
        "title": "Рост жалоб на ЖКХ в Елизово",
        "summary": "Жители недовольны качеством услуг.",
        "url": "https://example.com/2",
        "source": "kam24.ru",
        "category": "kamchatka",
        "published_at": "06:30",
        "sentiment": None,
        "ai_summary": None,
    },
]

FAKE_CLAUDE_RESPONSE = "ТОНАЛЬНОСТЬ: позитив\nСАММАРИ: Туристический поток на Камчатке вырос на 23% — рекордный показатель летнего сезона. Эксперты связывают это с развитием инфраструктуры."


@pytest.fixture
def analyzer():
    config = {"api_key": "fake-key", "model": "claude-haiku-4-5-20251001", "max_tokens": 300}
    return Analyzer(config)


def test_analyze_returns_list(analyzer):
    mock_client = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=FAKE_CLAUDE_RESPONSE)]
    mock_client.messages.create.return_value = mock_msg

    with patch.object(analyzer, "_client", mock_client):
        result = analyzer.analyze(SAMPLE_ITEMS[:1])

    assert isinstance(result, list)
    assert len(result) == 1


def test_analyze_fills_sentiment(analyzer):
    mock_client = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=FAKE_CLAUDE_RESPONSE)]
    mock_client.messages.create.return_value = mock_msg

    with patch.object(analyzer, "_client", mock_client):
        result = analyzer.analyze(SAMPLE_ITEMS[:1])

    assert result[0]["sentiment"] in ("позитив", "негатив", "нейтрально")


def test_analyze_fills_ai_summary(analyzer):
    mock_client = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=FAKE_CLAUDE_RESPONSE)]
    mock_client.messages.create.return_value = mock_msg

    with patch.object(analyzer, "_client", mock_client):
        result = analyzer.analyze(SAMPLE_ITEMS[:1])

    assert result[0]["ai_summary"] is not None
    assert len(result[0]["ai_summary"]) > 10


def test_analyze_skips_item_on_error(analyzer):
    mock_client = MagicMock()
    mock_client.messages.create.side_effect = Exception("API error")

    with patch.object(analyzer, "_client", mock_client):
        result = analyzer.analyze(SAMPLE_ITEMS[:1])

    assert result[0]["sentiment"] == "нейтрально"
    assert result[0]["ai_summary"] == result[0]["summary"]


def test_parse_sentiment_positive(analyzer):
    assert analyzer._parse_sentiment("ТОНАЛЬНОСТЬ: позитив\nСАММАРИ: ...") == "позитив"


def test_parse_sentiment_negative(analyzer):
    assert analyzer._parse_sentiment("ТОНАЛЬНОСТЬ: негатив\nСАММАРИ: ...") == "негатив"


def test_parse_sentiment_unknown_defaults_to_neutral(analyzer):
    assert analyzer._parse_sentiment("непонятный ответ") == "нейтрально"


def test_parse_summary(analyzer):
    text = "ТОНАЛЬНОСТЬ: позитив\nСАММАРИ: Краткое резюме статьи."
    assert analyzer._parse_summary(text) == "Краткое резюме статьи."
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_analyzer.py -v
```

Ожидаемый результат: `ModuleNotFoundError: No module named 'analyzer'`

- [ ] **Step 3: Создать `governor-bot/analyzer.py`**

```python
import logging
import anthropic


_PROMPT_TEMPLATE = """Ты — аналитик для Губернатора Камчатского края. Проанализируй новость и ответь СТРОГО в формате:

ТОНАЛЬНОСТЬ: позитив|негатив|нейтрально
САММАРИ: [2–3 предложения сути на русском языке]

ЗАГОЛОВОК: {title}
ТЕКСТ: {summary}"""


class Analyzer:
    def __init__(self, config: dict):
        self._config = config
        self._client = anthropic.Anthropic(api_key=config.get("api_key", ""))
        self._model = config.get("model", "claude-haiku-4-5-20251001")
        self._max_tokens = config.get("max_tokens", 300)

    def analyze(self, items: list[dict]) -> list[dict]:
        result = []
        for item in items:
            try:
                response_text = self._call_claude(item)
                item["sentiment"] = self._parse_sentiment(response_text)
                item["ai_summary"] = self._parse_summary(response_text)
            except Exception:
                logging.exception("Analyzer: ошибка для '%s'", item.get("title", ""))
                item["sentiment"] = "нейтрально"
                item["ai_summary"] = item.get("summary", "")
            result.append(item)
        return result

    def _call_claude(self, item: dict) -> str:
        prompt = _PROMPT_TEMPLATE.format(
            title=item.get("title", ""),
            summary=item.get("summary", "")[:1000],
        )
        message = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def _parse_sentiment(self, text: str) -> str:
        for line in text.splitlines():
            if line.startswith("ТОНАЛЬНОСТЬ:"):
                value = line.split(":", 1)[1].strip().lower()
                if "позитив" in value:
                    return "позитив"
                if "негатив" in value:
                    return "негатив"
                return "нейтрально"
        return "нейтрально"

    def _parse_summary(self, text: str) -> str:
        for line in text.splitlines():
            if line.startswith("САММАРИ:"):
                return line.split(":", 1)[1].strip()
        return text.strip()
```

- [ ] **Step 4: Прогнать тесты — все 8 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_analyzer.py -v
```

Ожидаемый результат: `8 passed`

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/analyzer.py governor-bot/tests/test_analyzer.py
git commit -m "feat(governor-bot): add Claude API analyzer with tests"
```

---

## Task 5: Digest Builder (TDD)

**Files:**
- Create: `governor-bot/digest_builder.py`
- Create: `governor-bot/tests/test_digest_builder.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_digest_builder.py`**

```python
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from digest_builder import DigestBuilder


ITEMS = [
    {
        "title": "Турпоток вырос на 23%",
        "ai_summary": "Рекордный сезон для края.",
        "url": "https://kam24.ru/1",
        "source": "kam24.ru",
        "category": "kamchatka",
        "published_at": "07:00",
        "sentiment": "позитив",
    },
    {
        "title": "Жалобы на ЖКХ в Елизово",
        "ai_summary": "Жители недовольны.",
        "url": "https://kam24.ru/2",
        "source": "kam24.ru",
        "category": "kamchatka",
        "published_at": "06:30",
        "sentiment": "негатив",
    },
    {
        "title": "Президент подписал пакет ДФО",
        "ai_summary": "Поддержка регионов на 2026–2028.",
        "url": "https://tass.ru/3",
        "source": "ТАСС",
        "category": "federal",
        "published_at": "06:00",
        "sentiment": "позитив",
    },
]

WEATHER = {"temp": 8, "description": "облачно"}


@pytest.fixture
def builder():
    return DigestBuilder(governor_name="Владимир Викторович")


def test_build_returns_string(builder):
    text = builder.build(ITEMS, WEATHER)
    assert isinstance(text, str)
    assert len(text) > 100


def test_build_contains_greeting(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "Владимир Викторович" in text


def test_build_contains_weather(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "+8" in text or "8°" in text


def test_build_contains_kamchatka_section(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "КАМЧАТКА" in text


def test_build_contains_federal_section(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "ФЕДЕРАЛЬНАЯ" in text


def test_build_sentiment_emoji_positive(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "🟢" in text


def test_build_sentiment_emoji_negative(builder):
    text = builder.build(ITEMS, WEATHER)
    assert "🔴" in text


def test_build_with_no_weather(builder):
    text = builder.build(ITEMS, None)
    assert isinstance(text, str)


def test_reputation_score(builder):
    score = builder.reputation_score(ITEMS)
    assert 0 <= score <= 100


def test_reputation_score_all_positive():
    builder = DigestBuilder(governor_name="Тест")
    items = [{"sentiment": "позитив"} for _ in range(5)]
    assert builder.reputation_score(items) == 100


def test_reputation_score_all_negative():
    builder = DigestBuilder(governor_name="Тест")
    items = [{"sentiment": "негатив"} for _ in range(5)]
    assert builder.reputation_score(items) == 0
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_digest_builder.py -v
```

Ожидаемый результат: `ModuleNotFoundError: No module named 'digest_builder'`

- [ ] **Step 3: Создать `governor-bot/digest_builder.py`**

```python
from datetime import date


_SENTIMENT_EMOJI = {
    "позитив": "🟢",
    "негатив": "🔴",
    "нейтрально": "⚪",
}

_WEATHER_ICON = "☁️"


class DigestBuilder:
    def __init__(self, governor_name: str = "Губернатор"):
        self.governor_name = governor_name

    def build(self, items: list[dict], weather: dict | None) -> str:
        today = date.today().strftime("%-d %B")
        weather_str = ""
        if weather:
            temp = weather.get("temp", "?")
            desc = weather.get("description", "")
            weather_str = f" · +{temp}°C {_WEATHER_ICON}"

        urgent = [i for i in items if i.get("sentiment") == "негатив"]
        kamchatka = [i for i in items if i.get("category") == "kamchatka"]
        federal = [i for i in items if i.get("category") == "federal"]
        world = [i for i in items if i.get("category") not in ("kamchatka", "federal")]

        rep = self.reputation_score(items)
        total = len(items)

        parts = [
            f"🌅 *Доброе утро, {self.governor_name}.*\n",
            f"📅 {today}{weather_str}",
            f"📊 Репутация края: {rep}% позитив",
            f"📰 За ночь: {total} материалов\n",
        ]

        if urgent:
            parts.append("━━━━━━━━━━━━━━━━")
            parts.append("⚡ *ТРЕБУЕТ ВНИМАНИЯ*")
            parts.append("━━━━━━━━━━━━━━━━")
            for item in urgent[:3]:
                parts.append(self._format_item(item))

        if kamchatka:
            parts.append("━━━━━━━━━━━━━━━━")
            parts.append("🏔 *КАМЧАТКА*")
            parts.append("━━━━━━━━━━━━━━━━")
            for item in kamchatka[:5]:
                parts.append(self._format_item(item))

        if federal:
            parts.append("\n━━━━━━━━━━━━━━━━")
            parts.append("🇷🇺 *ФЕДЕРАЛЬНАЯ ПОВЕСТКА*")
            parts.append("━━━━━━━━━━━━━━━━")
            for item in federal[:5]:
                parts.append(self._format_item(item))

        if world:
            parts.append("\n━━━━━━━━━━━━━━━━")
            parts.append("🌐 *МИР И БИЗНЕС*")
            parts.append("━━━━━━━━━━━━━━━━")
            for item in world[:3]:
                parts.append(self._format_item(item))

        parts.append("\n──────────────────")
        parts.append("💬 /утро · /тема · /репутация · /мои\\_каналы")

        return "\n".join(parts)

    def _format_item(self, item: dict) -> str:
        emoji = _SENTIMENT_EMOJI.get(item.get("sentiment", "нейтрально"), "⚪")
        title = item.get("title", "")
        summary = item.get("ai_summary") or item.get("summary", "")
        source = item.get("source", "")
        url = item.get("url", "")
        time_str = item.get("published_at", "")
        time_part = f" · {time_str}" if time_str else ""
        return f"{emoji} {title}\n{summary}\n📌 {source}{time_part} · [читать]({url})\n"

    def reputation_score(self, items: list[dict]) -> int:
        if not items:
            return 50
        positive = sum(1 for i in items if i.get("sentiment") == "позитив")
        return round(positive / len(items) * 100)
```

- [ ] **Step 4: Прогнать тесты — все 11 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_digest_builder.py -v
```

Ожидаемый результат: `11 passed`

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/digest_builder.py governor-bot/tests/test_digest_builder.py
git commit -m "feat(governor-bot): add digest builder with tests"
```

---

## Task 6: Bot — точка входа, команды, планировщик

**Files:**
- Create: `governor-bot/bot.py`

> Этот модуль интегрирует все предыдущие. Тесты для него — интеграционные и требуют реального токена. Проверяем запуском в test-режиме.

- [ ] **Step 1: Создать `governor-bot/bot.py`**

```python
import asyncio
import logging
import sys
from pathlib import Path

import yaml
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from analyzer import Analyzer
from collectors.rss import RssCollector
from collectors.weather import WeatherCollector
from digest_builder import DigestBuilder
from storage import Storage


def load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_logging(config: dict):
    log_file = config.get("logging", {}).get("file", "logs/governor_bot.log")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, config.get("logging", {}).get("level", "INFO").upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


async def collect_and_analyze(config: dict) -> tuple[list[dict], dict | None]:
    feeds = config.get("rss_feeds", [])
    items = RssCollector(feeds).fetch()
    weather = WeatherCollector(config.get("weather", {})).fetch()
    if items:
        items = Analyzer(config.get("claude", {})).analyze(items)
    return items, weather


async def send_digest(app: Application, config: dict, chat_id: int):
    logging.info("Формирую дайджест для chat_id=%s", chat_id)
    items, weather = await collect_and_analyze(config)
    governor_name = config.get("governor", {}).get("name", "Губернатор")
    text = DigestBuilder(governor_name=governor_name).build(items, weather)
    await app.bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
    logging.info("Дайджест отправлен: %d материалов", len(items))


def make_handlers(config: dict, storage: Storage):
    allowed_id = config.get("telegram", {}).get("allowed_user_id", 0)

    def guard(func):
        async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
            if update.effective_user.id != allowed_id:
                await update.message.reply_text("Доступ закрыт.")
                return
            return await func(update, ctx)
        wrapper.__name__ = func.__name__
        return wrapper

    @guard
    async def cmd_utro(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⏳ Формирую дайджест...")
        items, weather = await collect_and_analyze(config)
        governor_name = config.get("governor", {}).get("name", "Губернатор")
        text = DigestBuilder(governor_name=governor_name).build(items, weather)
        await update.message.reply_text(text, parse_mode="Markdown")

    @guard
    async def cmd_add_channel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not ctx.args:
            await update.message.reply_text("Укажите канал: /добавить\\_канал @имя\\_канала")
            return
        channel = ctx.args[0]
        storage.add_channel(channel)
        await update.message.reply_text(f"✅ Канал {channel} добавлен.")

    @guard
    async def cmd_remove_channel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not ctx.args:
            await update.message.reply_text("Укажите канал: /удалить\\_канал @имя\\_канала")
            return
        channel = ctx.args[0]
        storage.remove_channel(channel)
        await update.message.reply_text(f"❌ Канал {channel} удалён.")

    @guard
    async def cmd_list_channels(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        channels = storage.list_channels()
        if channels:
            text = "📋 Отслеживаемые каналы:\n" + "\n".join(channels)
        else:
            text = "Нет добавленных каналов."
        await update.message.reply_text(text)

    @guard
    async def cmd_set_time(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not ctx.args:
            await update.message.reply_text("Укажите время: /время 08:30")
            return
        time_str = ctx.args[0]
        try:
            h, m = time_str.split(":")
            assert 0 <= int(h) <= 23 and 0 <= int(m) <= 59
        except Exception:
            await update.message.reply_text("Неверный формат. Пример: /время 08:30")
            return
        storage.set_setting("digest_time", time_str)
        await update.message.reply_text(f"⏰ Время дайджеста установлено: {time_str}")

    @guard
    async def cmd_current_time(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        t = storage.get_setting("digest_time", config.get("governor", {}).get("digest_time", "07:00"))
        await update.message.reply_text(f"⏰ Текущее время дайджеста: {t}")

    @guard
    async def cmd_reputation(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        items, _ = await collect_and_analyze(config)
        builder = DigestBuilder(governor_name=config.get("governor", {}).get("name", "Губернатор"))
        rep = builder.reputation_score(items)
        pos = sum(1 for i in items if i.get("sentiment") == "позитив")
        neg = sum(1 for i in items if i.get("sentiment") == "негатив")
        await update.message.reply_text(
            f"📊 *Репутация края сегодня:* {rep}% позитив\n"
            f"🟢 {pos} позитивных · 🔴 {neg} негативных · из {len(items)} материалов",
            parse_mode="Markdown",
        )

    @guard
    async def cmd_add_item(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not ctx.args:
            await update.message.reply_text("Укажите ссылку: /добавить https://...")
            return
        url = ctx.args[0]
        title = " ".join(ctx.args[1:]) if len(ctx.args) > 1 else url
        storage.save_item(url, title)
        await update.message.reply_text(f"💾 Сохранено: {title}")

    @guard
    async def cmd_saved(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        items = storage.list_saved_items()
        if not items:
            await update.message.reply_text("Нет сохранённых материалов.")
            return
        lines = [f"💾 *Сохранённые материалы:*"]
        for it in items[:10]:
            lines.append(f"• [{it['title']}]({it['url']})")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        text = (
            "📋 *Команды:*\n"
            "/утро — дайджест прямо сейчас\n"
            "/репутация — репутационный счёт\n"
            "/добавить [ссылка] — сохранить материал\n"
            "/сохранённое — список сохранённых\n"
            "/добавить\\_канал @канал — добавить канал\n"
            "/удалить\\_канал @канал — удалить канал\n"
            "/мои\\_каналы — список каналов\n"
            "/время 07:30 — изменить время рассылки\n"
            "/время\\_сейчас — текущее время рассылки\n"
            "/помощь — эта справка"
        )
        await update.message.reply_text(text, parse_mode="Markdown")

    return [
        CommandHandler("утро", cmd_utro),
        CommandHandler("репутация", cmd_reputation),
        CommandHandler("добавить", cmd_add_item),
        CommandHandler("сохранённое", cmd_saved),
        CommandHandler("добавить_канал", cmd_add_channel),
        CommandHandler("удалить_канал", cmd_remove_channel),
        CommandHandler("мои_каналы", cmd_list_channels),
        CommandHandler("время", cmd_set_time),
        CommandHandler("время_сейчас", cmd_current_time),
        CommandHandler("помощь", cmd_help),
        CommandHandler("start", cmd_help),
    ]


async def main():
    config = load_config()
    setup_logging(config)
    logging.info("=== Губернатор-бот запускается ===")

    db_path = config.get("storage", {}).get("db_path", "governor_bot.db")
    storage = Storage(db_path)

    token = config["telegram"]["bot_token"]
    chat_id = config["telegram"]["allowed_user_id"]
    digest_time = storage.get_setting(
        "digest_time", config.get("governor", {}).get("digest_time", "07:00")
    )
    hour, minute = map(int, digest_time.split(":"))

    app = Application.builder().token(token).build()
    for handler in make_handlers(config, storage):
        app.add_handler(handler)

    scheduler = AsyncIOScheduler(timezone="Asia/Kamchatka")
    scheduler.add_job(
        send_digest,
        trigger="cron",
        hour=hour,
        minute=minute,
        args=[app, config, chat_id],
    )
    scheduler.start()
    logging.info("Планировщик: дайджест в %02d:%02d по Камчатке", hour, minute)

    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    logging.info("Бот запущен. Ожидаю команды...")

    try:
        await asyncio.Event().wait()
    finally:
        scheduler.shutdown()
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
        storage.close()


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Запустить все тесты — должны пройти все 33**

```bash
cd governor-bot
python -m pytest tests/ -v
```

Ожидаемый результат: `33 passed` (9 + 5 + 8 + 11)

- [ ] **Step 3: Проверить что модуль импортируется без ошибок**

```bash
cd governor-bot
python -c "import bot; print('OK')"
```

Ожидаемый результат: `OK`

- [ ] **Step 4: Коммит**

```bash
git add governor-bot/bot.py
git commit -m "feat(governor-bot): add bot entrypoint with commands and scheduler"
```

---

## Task 7: Первый запуск и проверка (ручной)

> Требует реальных API-ключей в `config.yaml`.

- [ ] **Step 1: Заполнить `governor-bot/config.yaml`**

- `telegram.bot_token` — токен от @BotFather
- `telegram.allowed_user_id` — ваш Telegram ID (узнать через @userinfobot)
- `claude.api_key` — ключ с console.anthropic.com
- `weather.api_key` — ключ с openweathermap.org

- [ ] **Step 2: Запустить бот**

```bash
cd governor-bot
python bot.py
```

Ожидаемый результат в консоли:
```
=== Губернатор-бот запускается ===
Планировщик: дайджест в 07:00 по Камчатке
Бот запущен. Ожидаю команды...
```

- [ ] **Step 3: Проверить в Telegram**

Открыть бот, написать `/помощь` — должен ответить списком команд.

- [ ] **Step 4: Проверить дайджест**

Написать `/утро` — должен получить дайджест с новостями (займёт 1–3 минуты).

- [ ] **Step 5: Финальный коммит**

```bash
git add governor-bot/
git commit -m "feat(governor-bot): complete demo P0 — bot ready for first run"
```

---

## Итоговая структура

После Task 6:

```
governor-bot/
├── bot.py              ✅ точка входа
├── config.yaml         ✅ (заполнить ключами)
├── requirements.txt    ✅
├── storage.py          ✅ SQLite
├── analyzer.py         ✅ Claude API
├── digest_builder.py   ✅ форматирование
├── collectors/
│   ├── __init__.py     ✅
│   ├── rss.py          ✅ RSS-ленты
│   └── weather.py      ✅ погода
├── tests/              ✅ 33 теста
└── logs/               ✅
```

**Запуск:** `cd governor-bot && python bot.py`
