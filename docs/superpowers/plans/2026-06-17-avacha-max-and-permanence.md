# АВАЧА: постоянная работа + источник MAX (Фаза 1) — План реализации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Сделать бота АВАЧА постоянно работающим сервисом 24/7 с гарантированным сбором из Telegram-каналов и добавить мессенджер MAX как новый источник новостей.

**Architecture:** Telegram-каналы читаются через Telethon (любой публичный канал по @имени) — починка состоит в авторизации сессии на VPS. MAX работает по push-модели: фоновый поток-приёмник принимает сообщения из каналов, куда добавлен бот, и складывает их в таблицу `max_messages`; коллектор `collect_max` читает буфер за последние 24 ч и отдаёт в общий конвейер дайджеста.

**Tech Stack:** Python 3.11, python-telegram-bot, Telethon, SQLite (`storage.py`), requests (MAX Bot API), pytest/pytest-asyncio.

Рабочая директория всех путей — `governor-bot/`. Тесты запускаются из `governor-bot/` командой `python -m pytest`.

Спецификация: `docs/superpowers/specs/2026-06-17-avacha-max-and-permanence-design.md`.

---

## Task 1: Хранилище — колонка `platform` в таблице `channels`

**Files:**
- Modify: `governor-bot/storage.py` (init_db миграция; get_channels; add_channel; remove_channel; новый get_all_channels)
- Test: `governor-bot/tests/test_storage_max.py` (создать)

- [ ] **Step 1: Написать падающие тесты**

Создать `governor-bot/tests/test_storage_max.py`:

```python
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def test_add_channel_defaults_to_telegram():
    storage.add_channel("kamgov")
    assert storage.get_channels(platform="telegram") == ["kamgov"]
    assert storage.get_channels(platform="max") == []


def test_add_channel_with_max_platform():
    storage.add_channel("kam_max", platform="max")
    assert storage.get_channels(platform="max") == ["kam_max"]
    assert storage.get_channels(platform="telegram") == []


def test_get_channels_default_returns_telegram_only():
    storage.add_channel("tg_chan")
    storage.add_channel("max_chan", platform="max")
    assert storage.get_channels() == ["tg_chan"]


def test_same_name_different_platforms_coexist():
    assert storage.add_channel("dvuhimya") is True
    assert storage.add_channel("dvuhimya", platform="max") is True
    assert storage.get_channels(platform="telegram") == ["dvuhimya"]
    assert storage.get_channels(platform="max") == ["dvuhimya"]


def test_remove_channel_respects_platform():
    storage.add_channel("c1", platform="max")
    assert storage.remove_channel("c1", platform="telegram") is False
    assert storage.remove_channel("c1", platform="max") is True
    assert storage.get_channels(platform="max") == []


def test_get_all_channels_returns_platform():
    storage.add_channel("tg1")
    storage.add_channel("mx1", platform="max")
    rows = storage.get_all_channels()
    pairs = {(r["username"], r["platform"]) for r in rows}
    assert pairs == {("tg1", "telegram"), ("mx1", "max")}
```

- [ ] **Step 2: Запустить тесты — убедиться, что падают**

Run: `python -m pytest tests/test_storage_max.py -v`
Expected: FAIL (`add_channel() got an unexpected keyword argument 'platform'` и др.)

- [ ] **Step 3: Реализовать миграцию и обновить функции**

В `governor-bot/storage.py`, внутри `init_db()` после блока миграции `reputation_score` добавить миграцию `platform`:

```python
    try:
        with get_db() as conn:
            conn.execute("ALTER TABLE channels ADD COLUMN platform TEXT NOT NULL DEFAULT 'telegram'")
    except Exception:
        pass  # column already exists
```

Заменить функции `get_channels`, `add_channel`, `remove_channel` на:

```python
def get_channels(platform: str = "telegram") -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username FROM channels WHERE is_active = 1 AND platform = ?",
            (platform,),
        ).fetchall()
        return [r["username"] for r in rows]


def get_all_channels() -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username, platform FROM channels WHERE is_active = 1 ORDER BY platform, username"
        ).fetchall()
        return [dict(r) for r in rows]


def add_channel(username: str, platform: str = "telegram") -> bool:
    username = username.lstrip("@")
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO channels (username, platform) VALUES (?, ?)",
                (username, platform),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def remove_channel(username: str, platform: str = "telegram") -> bool:
    username = username.lstrip("@")
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE channels SET is_active = 0 WHERE username = ? AND platform = ? AND is_active = 1",
            (username, platform),
        )
        return cur.rowcount > 0
```

Также в `init_db()` изменить определение таблицы `channels`: убрать `UNIQUE` с `username` и сделать составную уникальность (username, platform), чтобы одинаковые имена на разных платформах сосуществовали. Заменить строки таблицы channels на:

```sql
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                platform TEXT NOT NULL DEFAULT 'telegram',
                is_active INTEGER DEFAULT 1,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(username, platform)
            );
```

Примечание: для существующих БД на сервере уникальность по одному `username` уже создана; миграция `ALTER TABLE` добавляет колонку. Для теста `test_same_name_different_platforms_coexist` важна свежая БД (фикстура создаёт её с нуля), что соответствует поведению тестов.

- [ ] **Step 4: Запустить тесты — убедиться, что проходят**

Run: `python -m pytest tests/test_storage_max.py tests/test_storage.py tests/test_storage_p1.py -v`
Expected: PASS (новые тесты + старые без регрессий)

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/storage.py governor-bot/tests/test_storage_max.py
git commit -m "feat(governor-bot): add platform column to channels (telegram/max)"
```

---

## Task 2: Хранилище — таблица `max_messages` (буфер)

**Files:**
- Modify: `governor-bot/storage.py` (init_db: новая таблица; новые функции save_max_message, get_max_messages)
- Test: `governor-bot/tests/test_storage_max.py` (дополнить)

- [ ] **Step 1: Написать падающие тесты**

Добавить в конец `governor-bot/tests/test_storage_max.py`:

```python
from datetime import datetime, timedelta


def test_save_max_message_inserts_and_dedups():
    assert storage.save_max_message("kanal", "m1", "Текст поста", "https://max.ru/kanal/1") is True
    assert storage.save_max_message("kanal", "m1", "Текст поста", "https://max.ru/kanal/1") is False
    msgs = storage.get_max_messages(["kanal"])
    assert len(msgs) == 1
    assert msgs[0]["text"] == "Текст поста"
    assert msgs[0]["url"] == "https://max.ru/kanal/1"


def test_get_max_messages_filters_by_channel():
    storage.save_max_message("a", "1", "из a")
    storage.save_max_message("b", "1", "из b")
    msgs = storage.get_max_messages(["a"])
    assert [m["channel"] for m in msgs] == ["a"]


def test_get_max_messages_respects_hours_back():
    storage.save_max_message("a", "old", "старое")
    with storage.get_db() as conn:
        old_ts = (datetime.utcnow() - timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("UPDATE max_messages SET received_at = ? WHERE message_id = 'old'", (old_ts,))
    storage.save_max_message("a", "new", "свежее")
    msgs = storage.get_max_messages(["a"], hours_back=24)
    assert [m["message_id"] for m in msgs] == ["new"]


def test_get_max_messages_empty_for_unknown_channel():
    storage.save_max_message("a", "1", "x")
    assert storage.get_max_messages(["nope"]) == []
```

- [ ] **Step 2: Запустить тесты — убедиться, что падают**

Run: `python -m pytest tests/test_storage_max.py -k max_message -v`
Expected: FAIL (`module 'storage' has no attribute 'save_max_message'`)

- [ ] **Step 3: Реализовать таблицу и функции**

В `governor-bot/storage.py` в `init_db()` добавить в `executescript` ещё одну таблицу (внутри той же строки скрипта):

```sql
            CREATE TABLE IF NOT EXISTS max_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                message_id TEXT NOT NULL,
                text TEXT NOT NULL,
                url TEXT,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(channel, message_id)
            );
```

Добавить функции в конец `storage.py`:

```python
def save_max_message(channel: str, message_id: str, text: str, url: str = None) -> bool:
    """Сохранить сообщение MAX в буфер. False — если такое уже есть (дубль)."""
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO max_messages (channel, message_id, text, url) VALUES (?, ?, ?, ?)",
                (channel, message_id, text, url),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_max_messages(channels: list, hours_back: int = 24) -> list:
    if not channels:
        return []
    from datetime import datetime, timedelta
    cutoff = (datetime.utcnow() - timedelta(hours=hours_back)).strftime("%Y-%m-%d %H:%M:%S")
    placeholders = ",".join("?" for _ in channels)
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT channel, message_id, text, url, received_at FROM max_messages "
            f"WHERE channel IN ({placeholders}) AND received_at >= ? "
            f"ORDER BY received_at DESC",
            (*channels, cutoff),
        ).fetchall()
    return [dict(r) for r in rows]
```

- [ ] **Step 4: Запустить тесты — убедиться, что проходят**

Run: `python -m pytest tests/test_storage_max.py -v`
Expected: PASS

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/storage.py governor-bot/tests/test_storage_max.py
git commit -m "feat(governor-bot): add max_messages buffer table and accessors"
```

---

## Task 3: Коллектор `collectors/max_ch.py` — чтение буфера

**Files:**
- Create: `governor-bot/collectors/max_ch.py`
- Test: `governor-bot/tests/test_max_collector.py` (создать)

- [ ] **Step 1: Написать падающий тест**

Создать `governor-bot/tests/test_max_collector.py`:

```python
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage
from collectors.max_ch import collect_max


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def test_collect_max_returns_common_item_format():
    storage.save_max_message("kamnews", "10", "В Петропавловске открыли новую школу", "https://max.ru/kamnews/10")
    items = collect_max(["kamnews"])
    assert len(items) == 1
    item = items[0]
    assert item["title"]
    assert item["url"] == "https://max.ru/kamnews/10"
    assert item["type"] == "max"
    assert item["source"] == "MAX kamnews"
    assert "summary" in item and "published" in item


def test_collect_max_empty_when_no_channels():
    assert collect_max([]) == []


def test_collect_max_title_truncated():
    long_text = "А" * 300
    storage.save_max_message("c", "1", long_text)
    items = collect_max(["c"])
    assert len(items[0]["title"]) <= 100
```

- [ ] **Step 2: Запустить тест — убедиться, что падает**

Run: `python -m pytest tests/test_max_collector.py -v`
Expected: FAIL (`No module named 'collectors.max_ch'`)

- [ ] **Step 3: Реализовать коллектор**

Создать `governor-bot/collectors/max_ch.py`:

```python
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
```

- [ ] **Step 4: Запустить тест — убедиться, что проходит**

Run: `python -m pytest tests/test_max_collector.py -v`
Expected: PASS

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/collectors/max_ch.py governor-bot/tests/test_max_collector.py
git commit -m "feat(governor-bot): add MAX collector reading from buffer"
```

---

## Task 4: Приёмник MAX — `collectors/max_receiver.py`

Приёмник опрашивает MAX Bot API (long-polling) и сохраняет сообщения из каналов в буфер. MAX Bot API наследует структуру TamTam Bot API: `GET {base}/updates?access_token=...&marker=...&limit=...&timeout=...` → `{"updates": [...], "marker": N}`.

**ВНИМАНИЕ (риск, см. спеку):** точные имена полей MAX могут отличаться. Парсинг изолирован в функции `_parse_update`, чтобы правка была локальной. Базовый URL вынесен в константу.

**Files:**
- Create: `governor-bot/collectors/max_receiver.py`
- Test: `governor-bot/tests/test_max_receiver.py` (создать)

- [ ] **Step 1: Написать падающий тест**

Создать `governor-bot/tests/test_max_receiver.py`:

```python
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage
from collectors.max_receiver import _parse_update, _store_update


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.db"))
    storage.init_db()
    yield


def _sample_update():
    return {
        "update_type": "message_created",
        "message": {
            "body": {"mid": "msg-42", "text": "Новость из MAX-канала"},
            "recipient": {"chat_type": "channel", "chat_id": -100, "chat_title": "kamchatka_max"},
        },
    }


def test_parse_update_extracts_fields():
    parsed = _parse_update(_sample_update())
    assert parsed == {
        "channel": "kamchatka_max",
        "message_id": "msg-42",
        "text": "Новость из MAX-канала",
        "url": None,
    }


def test_parse_update_ignores_non_message():
    assert _parse_update({"update_type": "bot_started"}) is None


def test_parse_update_ignores_empty_text():
    upd = _sample_update()
    upd["message"]["body"]["text"] = "   "
    assert _parse_update(upd) is None


def test_store_update_saves_only_subscribed_channels():
    _store_update(_sample_update(), subscribed={"kamchatka_max"})
    assert len(storage.get_max_messages(["kamchatka_max"])) == 1


def test_store_update_skips_unsubscribed():
    _store_update(_sample_update(), subscribed={"other"})
    assert storage.get_max_messages(["kamchatka_max"]) == []
```

- [ ] **Step 2: Запустить тест — убедиться, что падает**

Run: `python -m pytest tests/test_max_receiver.py -v`
Expected: FAIL (`No module named 'collectors.max_receiver'`)

- [ ] **Step 3: Реализовать приёмник**

Создать `governor-bot/collectors/max_receiver.py`:

```python
"""Фоновый приёмник сообщений MAX (long-polling Bot API) → буфер storage.max_messages.

Запускается в отдельном демон-потоке из bot.py. На каждой итерации опрашивает
/updates, парсит сообщения каналов и сохраняет те, что относятся к отслеживаемым
MAX-каналам (storage.get_channels(platform="max")).
"""
import logging
import time

import requests

import storage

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
    channel = recipient.get("chat_title") or str(recipient.get("chat_id", ""))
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
            subscribed = set(storage.get_channels(platform="max"))
            for update in data.get("updates", []):
                if _store_update(update, subscribed):
                    logging.info("[MAX] Сохранено сообщение канала")
            marker = data.get("marker", marker)
        except Exception as e:
            logging.warning(f"[MAX] Ошибка приёма ({e}); пауза {_ERROR_BACKOFF}с")
            time.sleep(_ERROR_BACKOFF)
```

- [ ] **Step 4: Запустить тест — убедиться, что проходит**

Run: `python -m pytest tests/test_max_receiver.py -v`
Expected: PASS

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/collectors/max_receiver.py governor-bot/tests/test_max_receiver.py
git commit -m "feat(governor-bot): add MAX update receiver (long-polling)"
```

---

## Task 5: Конфиг — секция `max`

**Files:**
- Modify: `governor-bot/config.yaml` (добавить секцию max)

- [ ] **Step 1: Добавить секцию в config.yaml**

В `governor-bot/config.yaml` добавить (значение токена пользователь подставит позже; пустая строка = MAX выключен):

```yaml
max:
  bot_token: ""
```

- [ ] **Step 2: Проверить, что YAML валиден**

Run: `python -c "import yaml; print('max' in yaml.safe_load(open('config.yaml', encoding='utf-8')))"`
Expected: `True`

- [ ] **Step 3: Коммит**

```bash
git add governor-bot/config.yaml
git commit -m "feat(governor-bot): add max.bot_token config section"
```

---

## Task 6: Команды бота — управление каналами с платформой

**Files:**
- Modify: `governor-bot/bot.py` (cmd_add_channel, cmd_remove_channel, cmd_my_channels, cmd_help)
- Test: `governor-bot/tests/test_channel_commands.py` (создать)

Парсинг платформы: первый аргумент `max` (без учёта регистра) → платформа MAX, имя берётся из второго аргумента. Иначе платформа telegram, имя — из первого аргумента. Вынесем парсер в чистую функцию `_parse_channel_args`, чтобы протестировать без Telegram.

- [ ] **Step 1: Написать падающий тест**

Создать `governor-bot/tests/test_channel_commands.py`:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import _parse_channel_args


def test_parse_telegram_default():
    assert _parse_channel_args(["@kamgov"]) == ("kamgov", "telegram")


def test_parse_telegram_strips_at():
    assert _parse_channel_args(["kamgov"]) == ("kamgov", "telegram")


def test_parse_max_platform():
    assert _parse_channel_args(["max", "kam_max"]) == ("kam_max", "max")


def test_parse_max_case_insensitive():
    assert _parse_channel_args(["MAX", "kam_max"]) == ("kam_max", "max")


def test_parse_empty_returns_none():
    assert _parse_channel_args([]) is None


def test_parse_max_without_name_returns_none():
    assert _parse_channel_args(["max"]) is None
```

- [ ] **Step 2: Запустить тест — убедиться, что падает**

Run: `python -m pytest tests/test_channel_commands.py -v`
Expected: FAIL (`cannot import name '_parse_channel_args'`)

- [ ] **Step 3: Реализовать парсер и обновить команды**

В `governor-bot/bot.py` добавить функцию рядом с `_args` (после неё):

```python
def _parse_channel_args(args: list):
    """('@kanal',) -> ('kanal','telegram'); ('max','kanal') -> ('kanal','max').

    None, если аргументов нет или указан max без имени канала.
    """
    if not args:
        return None
    if args[0].lower() == "max":
        if len(args) < 2:
            return None
        return args[1].lstrip("@"), "max"
    return args[0].lstrip("@"), "telegram"
```

Заменить `cmd_add_channel` на:

```python
async def cmd_add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    parsed = _parse_channel_args(_args(update))
    if not parsed:
        await update.message.reply_text(
            "Использование:\n"
            "/добавить\\_канал @имя\\_канала — Telegram\n"
            "/добавить\\_канал max ИмяКанала — MAX",
            parse_mode=ParseMode.MARKDOWN,
        )
        return
    username, platform = parsed
    label = "MAX" if platform == "max" else "Telegram"
    if storage.add_channel(username, platform=platform):
        await update.message.reply_text(f"✅ Канал {username} ({label}) добавлен в мониторинг.")
    else:
        await update.message.reply_text(f"⚠️ Канал {username} ({label}) уже есть в списке.")
```

Заменить `cmd_remove_channel` на:

```python
async def cmd_remove_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    parsed = _parse_channel_args(_args(update))
    if not parsed:
        await update.message.reply_text(
            "Использование:\n"
            "/удалить\\_канал @имя\\_канала — Telegram\n"
            "/удалить\\_канал max ИмяКанала — MAX",
            parse_mode=ParseMode.MARKDOWN,
        )
        return
    username, platform = parsed
    label = "MAX" if platform == "max" else "Telegram"
    if storage.remove_channel(username, platform=platform):
        await update.message.reply_text(f"✅ Канал {username} ({label}) удалён из мониторинга.")
    else:
        await update.message.reply_text(f"❓ Канал {username} ({label}) не найден в вашем списке.")
```

Заменить `cmd_my_channels` на:

```python
async def cmd_my_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    channels = storage.get_all_channels()
    if not channels:
        await update.message.reply_text("Список каналов пуст. Добавьте: /добавить\\_канал @канал")
        return
    label = {"telegram": "TG", "max": "MAX"}
    lines = ["📡 *Отслеживаемые каналы:*\n"]
    lines += [f"• \\[{label.get(ch['platform'], ch['platform'])}] {ch['username']}" for ch in channels]
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)
```

В `cmd_help` заменить блок «Управление каналами» на:

```python
        "*Управление каналами:*\n"
        "/добавить\\_канал @канал — Telegram-канал\n"
        "/добавить\\_канал max Имя — MAX-канал\n"
        "/удалить\\_канал @канал — убрать канал\n"
        "/мои\\_каналы — список каналов\n\n"
```

- [ ] **Step 4: Запустить тест — убедиться, что проходит**

Run: `python -m pytest tests/test_channel_commands.py -v`
Expected: PASS

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/bot.py governor-bot/tests/test_channel_commands.py
git commit -m "feat(governor-bot): channel commands support telegram/max platform"
```

---

## Task 7: Интеграция MAX в дайджест и запуск приёмника

**Files:**
- Modify: `governor-bot/bot.py` (импорты; `_generate_digest`; `main`)
- Test: `governor-bot/tests/test_digest_integration.py` (создать)

- [ ] **Step 1: Написать падающий тест**

Создать `governor-bot/tests/test_digest_integration.py` — проверяем, что MAX-элементы попадают в региональный отбор. Тестируем чистую функцию отбора, вынесенную из `_generate_digest`.

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import _select_for_analysis


def test_max_items_counted_as_regional():
    rss = [{"type": "regional", "title": "r"}, {"type": "federal", "title": "f"}]
    tg = [{"type": "telegram", "title": "t"}]
    mx = [{"type": "max", "title": "m"}]
    yt = [{"type": "video", "title": "v"}]
    selected, regional_n, federal_n = _select_for_analysis(rss, tg, mx, yt)
    titles = {i["title"] for i in selected}
    assert "m" in titles  # MAX попал в отбор
    assert regional_n == 3  # regional + telegram + max
    assert federal_n == 1
```

- [ ] **Step 2: Запустить тест — убедиться, что падает**

Run: `python -m pytest tests/test_digest_integration.py -v`
Expected: FAIL (`cannot import name '_select_for_analysis'`)

- [ ] **Step 3: Реализовать отбор, интеграцию и запуск приёмника**

В `governor-bot/bot.py` добавить импорты к существующим коллекторам:

```python
from collectors.max_ch import collect_max
from collectors import max_receiver
import threading
```

Добавить чистую функцию отбора (рядом с `_generate_digest`):

```python
def _select_for_analysis(rss_items, tg_items, mx_items, yt_items):
    """Приоритизация: региональное (Камчатка + TG + MAX), затем федеральное, затем видео."""
    regional = [i for i in (rss_items + tg_items + mx_items)
                if i.get("type") in ("regional", "telegram", "max")]
    federal = [i for i in rss_items if i.get("type") == "federal"]
    selected = regional[:22] + federal[:13] + yt_items[:5]
    return selected, len(regional), len(federal)
```

В `_generate_digest` заменить блок сбора Telegram и приоритизации. Найти строки от `channels = storage.get_channels()` до конца блока с логированием `Collected ...` и заменить на:

```python
    channels = storage.get_channels(platform="telegram")
    tg_items = collect_telegram(
        cfg["telegram"]["api_id"],
        cfg["telegram"]["api_hash"],
        cfg["telegram"]["phone"],
        channels,
    ) if channels else []

    max_channels = storage.get_channels(platform="max")
    mx_items = collect_max(max_channels) if max_channels else []

    all_items, regional_n, federal_n = _select_for_analysis(rss_items, tg_items, mx_items, yt_items)
    logging.info(f"Collected {len(rss_items + yt_items + tg_items + mx_items)} items, "
                 f"selected {len(all_items)} for analysis "
                 f"({regional_n} regional / {federal_n} federal)")
```

В `main()` после `storage.init_db()` и сидирования каналов, перед сборкой `Application`, добавить запуск приёмника MAX:

```python
    max_token = cfg.get("max", {}).get("bot_token")
    if max_token:
        threading.Thread(
            target=max_receiver.run_receiver, args=(max_token,), daemon=True
        ).start()
        logging.info("MAX-приёмник запущен в фоне")
    else:
        logging.info("MAX-токен не задан — приёмник MAX выключен")
```

В `main()` сидирование `default_channels` оставить как есть — оно использует `add_channel(ch)` (платформа telegram по умолчанию), что корректно.

- [ ] **Step 4: Запустить тесты — убедиться, что проходят**

Run: `python -m pytest tests/test_digest_integration.py -v`
Expected: PASS

- [ ] **Step 5: Прогнать весь набор тестов (нет регрессий)**

Run: `python -m pytest -v`
Expected: PASS (все тесты)

- [ ] **Step 6: Коммит**

```bash
git add governor-bot/bot.py governor-bot/tests/test_digest_integration.py
git commit -m "feat(governor-bot): include MAX source in digest and start receiver"
```

---

## Task 8: Деплой — гарантировать Telegram-сессию на VPS (runbook)

**Это ручная задача без юнит-теста** — зависит от внешнего сервера и интерактивной авторизации. Цель — выполнить блокирующий приоритет из спеки: на VPS должен существовать авторизованный `avacha_session.session`, иначе сбор из Telegram молча пуст.

**Files:**
- Modify: `governor-bot/deploy/setup_vps.sh` (добавить вывод-напоминание об авторизации)
- Create: `governor-bot/deploy/RUNBOOK.md` (порядок развёртывания)

- [ ] **Step 1: Добавить напоминание в setup_vps.sh**

В `governor-bot/deploy/setup_vps.sh` перед финальным `echo "=== Setup complete ==="` добавить:

```bash
# 6. Напоминание об интерактивной авторизации Telethon
if [ ! -f /home/avacha/governor-bot/avacha_session.session ]; then
  echo ">>> ВНИМАНИЕ: файл сессии Telethon не найден."
  echo ">>> Сбор из Telegram-каналов НЕ заработает, пока вы не авторизуетесь:"
  echo ">>>   sudo -u avacha /home/avacha/venv/bin/python -m collectors.telegram_ch --auth"
  echo ">>>   (выполнять из /home/avacha/governor-bot; ввести код из Telegram)"
fi
```

- [ ] **Step 2: Создать RUNBOOK.md**

Создать `governor-bot/deploy/RUNBOOK.md`:

```markdown
# Развёртывание АВАЧА на VPS

## Первичная установка
1. С локальной машины: `python deploy_to_vps.py` (заливает код, ставит зависимости, ставит и включает systemd-сервис `avacha`).
2. **Авторизовать Telethon-сессию на сервере (обязательно — иначе нет Telegram-каналов):**
   ```
   cd /home/avacha/governor-bot
   sudo -u avacha /home/avacha/venv/bin/python -m collectors.telegram_ch --auth
   ```
   Ввести номер телефона и код из Telegram. Создастся `avacha_session.session`.
3. Перезапустить сервис: `systemctl restart avacha`.
4. Проверить: `systemctl is-active avacha` → `active`; `systemctl is-enabled avacha` → `enabled`.

## Проверка постоянной работы
- Автозапуск после перезагрузки: `reboot`, затем `systemctl is-active avacha` → `active`.
- Перезапуск при падении: `systemctl kill avacha`, через ~15с `systemctl is-active avacha` → `active`.

## Проверка Telegram-сбора (жёсткое требование)
- В Telegram-боте: `/утро`. Дайджест должен содержать материалы из Telegram-каналов.
- Логи: `journalctl -u avacha -n 50 --no-pager` — не должно быть `[Telegram] Collector error`.

## MAX
- Прописать токен в `config.yaml` → `max.bot_token`, добавить бота в нужные MAX-каналы,
  затем `/добавить_канал max ИмяКанала`. Лог `MAX-приёмник запущен в фоне` подтверждает работу.

## Подготовка MAX-бота и токена (выполнить до настройки выше)
1. Создать бота в MAX через официального бот-менеджера MAX (аналог @BotFather).
   *(Актуальное имя бот-менеджера/URL кабинета разработчика уточнить — экосистема MAX молодая.)*
2. Получить **Bot API токен**.
3. Добавить бота участником/админом в каждый MAX-канал для мониторинга.
```

- [ ] **Step 3: Коммит**

```bash
git add governor-bot/deploy/setup_vps.sh governor-bot/deploy/RUNBOOK.md
git commit -m "docs(governor-bot): deploy runbook + telethon session reminder"
```

- [ ] **Step 4: Выполнить развёртывание (ручной шаг оператора)**

Выполнить по `RUNBOOK.md`: `python deploy_to_vps.py`, затем авторизовать сессию, перезапустить сервис, прогнать проверки постоянной работы и Telegram-сбора. Зафиксировать результат проверок.

---

## Финальная проверка

- [ ] Прогнать весь набор тестов из `governor-bot/`: `python -m pytest -v` → все PASS.
- [ ] Развёртывание по RUNBOOK выполнено, бот переживает `reboot` и `kill`.
- [ ] `/утро` на сервере содержит материалы из Telegram-каналов.
- [ ] `/добавить_канал max Имя` + `/мои_каналы` показывает MAX-канал; при наличии токена и сообщений MAX-материалы входят в дайджест.
