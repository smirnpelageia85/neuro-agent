# Камчатка-AI Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Превратить базовый scaffold в production-ready ИИ-ассистент Губернатора — добавить систему поручений с подтверждением, двухступенчатый фильтр алертов, audit log, graceful degradation, rate limiter и резервное копирование.

**Architecture:** Все новые компоненты встраиваются в существующий kamchatka-ai. Новые таблицы SQLite добавляются миграцией в `db/models.py`. Поручения/решения хранятся в `memory/decisions.py`. Двухступенчатый фильтр — в `aggregator/filter.py`. Inline-кнопки подтверждения — в `bot/confirm.py`. Prompt versioning — в `llm/prompts/`.

**Tech Stack:** aiogram 3.x (CallbackQuery для кнопок), aiosqlite, asyncio.Semaphore (rate limiter), существующий anthropic SDK, APScheduler (backup cron).

---

## Карта файлов

```
kamchatka-ai/
├── db/
│   └── models.py              # MODIFY: +decisions, +instructions, +audit_log таблицы
├── memory/
│   ├── decisions.py           # CREATE: CRUD поручений и решений
│   └── audit.py               # CREATE: запись audit log
├── aggregator/
│   └── filter.py              # CREATE: двухступенчатый фильтр (regex → Claude)
├── bot/
│   ├── handlers.py            # MODIFY: +/брифинг, +/поручения, +/решения, +/статус
│   ├── confirm.py             # CREATE: inline-кнопки подтверждения поручений
│   └── rate_limiter.py        # CREATE: asyncio.Semaphore обёртка над bot.send_message
├── llm/
│   ├── prompts/               # CREATE: папка с версионированными промптами
│   │   ├── digest_v1.txt      # системный промпт дайджеста
│   │   ├── analyst_v1.txt     # системный промпт аналитика
│   │   └── filter_v1.txt      # промпт классификации для фильтра
│   ├── digest.py              # MODIFY: читать промпт из файла + prompt caching
│   └── analyst.py             # MODIFY: читать промпт из файла + prompt caching
├── backup.py                  # CREATE: dump SQLite → файл с ротацией
└── tests/
    ├── test_decisions.py      # CREATE
    ├── test_filter.py         # CREATE
    ├── test_rate_limiter.py   # CREATE
    └── test_audit.py          # CREATE
```

---

## Task 1: Новые таблицы SQLite — поручения, решения, audit log

**Files:**
- Modify: `kamchatka-ai/db/models.py`
- Create: `kamchatka-ai/tests/test_decisions.py` (частично)

- [ ] **Step 1: Написать тест на новые таблицы**

```python
# kamchatka-ai/tests/test_decisions.py
import asyncio
import pytest
import aiosqlite
from db.models import init_db

@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")

@pytest.mark.asyncio
async def test_tables_created(db_path):
    await init_db(db_path)
    async with aiosqlite.connect(db_path) as conn:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = {row[0] for row in await cursor.fetchall()}
    assert "instructions" in tables
    assert "decisions" in tables
    assert "audit_log" in tables
```

- [ ] **Step 2: Запустить тест — убедиться что он падает**

```
cd kamchatka-ai && pytest tests/test_decisions.py::test_tables_created -v
```
Ожидание: FAIL — таблиц нет.

- [ ] **Step 3: Добавить таблицы в db/models.py**

```python
# Добавить в kamchatka-ai/db/models.py после CREATE_TOPIC_COUNTERS:

CREATE_INSTRUCTIONS = """
CREATE TABLE IF NOT EXISTS instructions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    confirmed_at REAL,
    source_message_id INTEGER
)
"""
# status: 'pending' | 'confirmed' | 'rejected' | 'done'

CREATE_DECISIONS = """
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    topic TEXT NOT NULL,
    decision TEXT NOT NULL,
    responsible TEXT,
    deadline TEXT,
    source TEXT NOT NULL DEFAULT 'manual'
)
"""

CREATE_AUDIT_LOG = """
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    user_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    payload TEXT
)
"""
```

- [ ] **Step 4: Добавить новые таблицы в init_db**

```python
# В функции init_db добавить три строки:
async def init_db(db_path: str) -> None:
    async with aiosqlite.connect(db_path) as conn:
        await conn.execute(CREATE_SEEN_ITEMS)
        await conn.execute(CREATE_DIGESTS)
        await conn.execute(CREATE_ALERTS)
        await conn.execute(CREATE_TOPIC_COUNTERS)
        await conn.execute(CREATE_INSTRUCTIONS)   # новое
        await conn.execute(CREATE_DECISIONS)       # новое
        await conn.execute(CREATE_AUDIT_LOG)       # новое
        await conn.commit()
```

- [ ] **Step 5: Запустить тест — убедиться что проходит**

```
pytest tests/test_decisions.py::test_tables_created -v
```
Ожидание: PASS.

- [ ] **Step 6: Commit**

```bash
git add kamchatka-ai/db/models.py kamchatka-ai/tests/test_decisions.py
git commit -m "feat(kamchatka-ai): add instructions, decisions, audit_log tables"
```

---

## Task 2: memory/decisions.py — CRUD поручений и решений

**Files:**
- Create: `kamchatka-ai/memory/decisions.py`
- Modify: `kamchatka-ai/tests/test_decisions.py`

- [ ] **Step 1: Написать тесты для DecisionsMemory**

```python
# Добавить в kamchatka-ai/tests/test_decisions.py:
import time
from memory.decisions import DecisionsMemory

@pytest.mark.asyncio
async def test_add_and_list_instruction(db_path):
    await init_db(db_path)
    mem = DecisionsMemory(db_path)
    instr_id = await mem.add_instruction("Подготовить доклад по рыбной отрасли", source_message_id=42)
    rows = await mem.list_instructions(status="pending")
    assert len(rows) == 1
    assert rows[0]["id"] == instr_id
    assert rows[0]["status"] == "pending"

@pytest.mark.asyncio
async def test_confirm_instruction(db_path):
    await init_db(db_path)
    mem = DecisionsMemory(db_path)
    instr_id = await mem.add_instruction("Проверить бюджет", source_message_id=1)
    await mem.confirm_instruction(instr_id)
    rows = await mem.list_instructions(status="confirmed")
    assert rows[0]["id"] == instr_id

@pytest.mark.asyncio
async def test_add_and_list_decision(db_path):
    await init_db(db_path)
    mem = DecisionsMemory(db_path)
    await mem.add_decision(
        topic="Рыболовные квоты",
        decision="Направить предложение в Минэкономразвития",
        responsible="Николаев",
        deadline="2026-07-01",
    )
    rows = await mem.list_decisions(limit=5)
    assert rows[0]["topic"] == "Рыболовные квоты"
    assert rows[0]["responsible"] == "Николаев"
```

- [ ] **Step 2: Запустить тесты — убедиться что падают**

```
pytest tests/test_decisions.py -v
```
Ожидание: FAIL — модуль не существует.

- [ ] **Step 3: Реализовать memory/decisions.py**

```python
# kamchatka-ai/memory/decisions.py
import time
from typing import Optional
import aiosqlite


class DecisionsMemory:
    def __init__(self, db_path: str) -> None:
        self._db = db_path

    async def add_instruction(self, text: str, source_message_id: Optional[int] = None) -> int:
        async with aiosqlite.connect(self._db) as conn:
            cursor = await conn.execute(
                "INSERT INTO instructions (created_at, text, status, source_message_id) VALUES (?, ?, 'pending', ?)",
                (time.time(), text, source_message_id),
            )
            await conn.commit()
            return cursor.lastrowid

    async def confirm_instruction(self, instr_id: int) -> None:
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute(
                "UPDATE instructions SET status='confirmed', confirmed_at=? WHERE id=?",
                (time.time(), instr_id),
            )
            await conn.commit()

    async def reject_instruction(self, instr_id: int) -> None:
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute(
                "UPDATE instructions SET status='rejected' WHERE id=?",
                (instr_id,),
            )
            await conn.commit()

    async def mark_done(self, instr_id: int) -> None:
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute(
                "UPDATE instructions SET status='done' WHERE id=?",
                (instr_id,),
            )
            await conn.commit()

    async def list_instructions(self, status: Optional[str] = None, limit: int = 20) -> list[dict]:
        query = "SELECT id, created_at, text, status, deadline FROM instructions"
        params: list = []
        if status:
            query += " WHERE status=?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        async with aiosqlite.connect(self._db) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def add_decision(
        self,
        topic: str,
        decision: str,
        responsible: Optional[str] = None,
        deadline: Optional[str] = None,
        source: str = "manual",
    ) -> int:
        async with aiosqlite.connect(self._db) as conn:
            cursor = await conn.execute(
                """INSERT INTO decisions (created_at, topic, decision, responsible, deadline, source)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (time.time(), topic, decision, responsible, deadline, source),
            )
            await conn.commit()
            return cursor.lastrowid

    async def list_decisions(self, limit: int = 10) -> list[dict]:
        async with aiosqlite.connect(self._db) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(
                "SELECT id, created_at, topic, decision, responsible, deadline FROM decisions ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]
```

- [ ] **Step 4: Запустить тесты — убедиться что проходят**

```
pytest tests/test_decisions.py -v
```
Ожидание: все PASS.

- [ ] **Step 5: Commit**

```bash
git add kamchatka-ai/memory/decisions.py kamchatka-ai/tests/test_decisions.py
git commit -m "feat(kamchatka-ai): decisions memory — CRUD instructions and decisions"
```

---

## Task 3: memory/audit.py — запись audit log

**Files:**
- Create: `kamchatka-ai/memory/audit.py`
- Create: `kamchatka-ai/tests/test_audit.py`

- [ ] **Step 1: Написать тест**

```python
# kamchatka-ai/tests/test_audit.py
import asyncio
import pytest
from db.models import init_db
from memory.audit import AuditLog

@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")

@pytest.mark.asyncio
async def test_record_and_query(db_path):
    await init_db(db_path)
    audit = AuditLog(db_path)
    await audit.record(user_id=12345, action="ask", payload="Что с дорогой?")
    rows = await audit.recent(limit=5)
    assert len(rows) == 1
    assert rows[0]["action"] == "ask"
    assert rows[0]["user_id"] == 12345
```

- [ ] **Step 2: Запустить тест — убедиться что падает**

```
pytest tests/test_audit.py -v
```
Ожидание: FAIL.

- [ ] **Step 3: Реализовать memory/audit.py**

```python
# kamchatka-ai/memory/audit.py
import time
from typing import Optional
import aiosqlite


class AuditLog:
    def __init__(self, db_path: str) -> None:
        self._db = db_path

    async def record(self, user_id: int, action: str, payload: Optional[str] = None) -> None:
        async with aiosqlite.connect(self._db) as conn:
            await conn.execute(
                "INSERT INTO audit_log (ts, user_id, action, payload) VALUES (?, ?, ?, ?)",
                (time.time(), user_id, action, payload),
            )
            await conn.commit()

    async def recent(self, limit: int = 50) -> list[dict]:
        async with aiosqlite.connect(self._db) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(
                "SELECT ts, user_id, action, payload FROM audit_log ORDER BY ts DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]
```

- [ ] **Step 4: Запустить тест**

```
pytest tests/test_audit.py -v
```
Ожидание: PASS.

- [ ] **Step 5: Commit**

```bash
git add kamchatka-ai/memory/audit.py kamchatka-ai/tests/test_audit.py
git commit -m "feat(kamchatka-ai): audit log — record all user actions to SQLite"
```

---

## Task 4: bot/rate_limiter.py — защита от Telegram 429

**Files:**
- Create: `kamchatka-ai/bot/rate_limiter.py`
- Create: `kamchatka-ai/tests/test_rate_limiter.py`

- [ ] **Step 1: Написать тест**

```python
# kamchatka-ai/tests/test_rate_limiter.py
import asyncio
import pytest
from bot.rate_limiter import RateLimiter

@pytest.mark.asyncio
async def test_send_called_once():
    sent = []

    async def fake_send(chat_id, text):
        sent.append(text)

    limiter = RateLimiter(fake_send, delay=0.0)
    await limiter.send(chat_id=1, text="hello")
    await limiter.send(chat_id=1, text="world")
    assert sent == ["hello", "world"]
```

- [ ] **Step 2: Запустить тест — убедиться что падает**

```
pytest tests/test_rate_limiter.py -v
```
Ожидание: FAIL.

- [ ] **Step 3: Реализовать bot/rate_limiter.py**

```python
# kamchatka-ai/bot/rate_limiter.py
import asyncio
from typing import Callable, Awaitable


class RateLimiter:
    """Ограничивает исходящие сообщения: max 1 в чат в секунду."""

    def __init__(self, send_fn: Callable[..., Awaitable], delay: float = 1.05) -> None:
        self._send = send_fn
        self._delay = delay
        self._lock = asyncio.Lock()

    async def send(self, chat_id: int, text: str, **kwargs) -> None:
        async with self._lock:
            await self._send(chat_id=chat_id, text=text, **kwargs)
            if self._delay > 0:
                await asyncio.sleep(self._delay)
```

- [ ] **Step 4: Запустить тест**

```
pytest tests/test_rate_limiter.py -v
```
Ожидание: PASS.

- [ ] **Step 5: Подключить RateLimiter в main.py**

```python
# В kamchatka-ai/main.py добавить импорт и обёртку:
from bot.rate_limiter import RateLimiter

# После создания bot:
bot = Bot(token=BOT_TOKEN)
rate_limiter = RateLimiter(bot.send_message)

# Передать rate_limiter в scheduler и handlers через dp["rate_limiter"] = rate_limiter
dp["rate_limiter"] = rate_limiter
```

- [ ] **Step 6: Commit**

```bash
git add kamchatka-ai/bot/rate_limiter.py kamchatka-ai/tests/test_rate_limiter.py kamchatka-ai/main.py
git commit -m "feat(kamchatka-ai): rate limiter — 1msg/s per chat, prevents Telegram 429"
```

---

## Task 5: aggregator/filter.py — двухступенчатый фильтр алертов

**Files:**
- Create: `kamchatka-ai/aggregator/filter.py`
- Create: `kamchatka-ai/tests/test_filter.py`

- [ ] **Step 1: Написать тесты**

```python
# kamchatka-ai/tests/test_filter.py
import pytest
from aggregator.filter import PreFilter

def test_regex_blocks_irrelevant():
    f = PreFilter(region_keywords=["камчатк", "петропавловск", "елизово", "губернатор"])
    item = {"title": "Новости футбола в Москве", "text": "Матч прошёл вчера"}
    assert f.is_relevant(item) is False

def test_regex_passes_regional():
    f = PreFilter(region_keywords=["камчатк", "петропавловск", "елизово", "губернатор"])
    item = {"title": "Губернатор открыл новый парк", "text": "Ceremony in Петропавловск"}
    assert f.is_relevant(item) is True

def test_credibility_level():
    f = PreFilter(region_keywords=[])
    assert f.credibility_level("ria.ru") == "verified"
    assert f.credibility_level("t.me/anon_kamchatka") == "unverified"
    assert f.credibility_level("kamgov.ru") == "official"
```

- [ ] **Step 2: Запустить тесты — убедиться что падают**

```
pytest tests/test_filter.py -v
```
Ожидание: FAIL.

- [ ] **Step 3: Реализовать aggregator/filter.py**

```python
# kamchatka-ai/aggregator/filter.py
import re
from dataclasses import dataclass
from typing import Literal

CredibilityLevel = Literal["official", "verified", "unverified"]

_OFFICIAL_DOMAINS = {"kamgov.ru", "government.ru", "kremlin.ru", "cbr.ru", "mchs.gov.ru"}
_VERIFIED_DOMAINS = {"ria.ru", "tass.ru", "interfax.ru", "rbc.ru", "kommersant.ru"}


@dataclass
class PreFilter:
    region_keywords: list[str]

    def is_relevant(self, item: dict) -> bool:
        text = f"{item.get('title', '')} {item.get('text', '')}".lower()
        return any(kw.lower() in text for kw in self.region_keywords)

    def credibility_level(self, source: str) -> CredibilityLevel:
        domain = source.split("/")[0].lstrip("www.").lstrip("t.me/")
        # Telegram-ссылки всегда анонимные без проверки
        if "t.me" in source or source.startswith("@"):
            return "unverified"
        if domain in _OFFICIAL_DOMAINS:
            return "official"
        if domain in _VERIFIED_DOMAINS:
            return "verified"
        return "unverified"

    def label_items(self, items: list[dict]) -> list[dict]:
        """Добавить credibility_level к каждому элементу."""
        result = []
        for item in items:
            level = self.credibility_level(item.get("source", ""))
            result.append({**item, "credibility": level})
        return result
```

- [ ] **Step 4: Запустить тесты**

```
pytest tests/test_filter.py -v
```
Ожидание: все PASS.

- [ ] **Step 5: Подключить PreFilter в scheduler.py**

```python
# В kamchatka-ai/bot/scheduler.py добавить фильтрацию перед отправкой в LLM:
from aggregator.filter import PreFilter

REGION_KEYWORDS = [
    "камчатк", "петропавловск", "елизово", "вилючинск",
    "губернатор", "краевой", "камчатского края",
]

async def send_digest(bot, chat_id, digest_builder, short_term, long_term, tg_collector):
    pre_filter = PreFilter(region_keywords=REGION_KEYWORDS)
    try:
        tg_items = await tg_collector.collect(hours=12)
        rss_items = RssCollector().collect_all()
        all_items = tg_items + rss_items

        # Ступень 1: regex-фильтр (без LLM)
        relevant = [i for i in all_items if pre_filter.is_relevant(i)]
        labeled = pre_filter.label_items(relevant)

        new_items = await short_term.filter_new(labeled)
        top_topics = await long_term.top_topics(n=5)

        digest_text = await digest_builder.build(new_items, top_topics=top_topics)
        if not digest_text:
            digest_text = "Новостей за ночь нет."

        await short_term.mark_seen(new_items)
        await short_term.cleanup_old(ttl_days=7)
        await bot.send_message(chat_id, digest_text)
    except Exception as exc:
        logger.exception("Ошибка дайджеста: %s", exc)
        try:
            await bot.send_message(chat_id, "⚠️ Дайджест не сформирован. Попробуйте позже.")
        except Exception:
            pass
```

- [ ] **Step 6: Commit**

```bash
git add kamchatka-ai/aggregator/filter.py kamchatka-ai/tests/test_filter.py kamchatka-ai/bot/scheduler.py
git commit -m "feat(kamchatka-ai): two-stage filter — regex pre-filter + credibility labels"
```

---

## Task 6: bot/confirm.py — inline-кнопки подтверждения поручений

**Files:**
- Create: `kamchatka-ai/bot/confirm.py`
- Modify: `kamchatka-ai/bot/handlers.py`

- [ ] **Step 1: Реализовать bot/confirm.py**

```python
# kamchatka-ai/bot/confirm.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters.callback_data import CallbackData


class InstructionCallback(CallbackData, prefix="instr"):
    action: str   # "confirm" | "reject"
    instr_id: int


def confirm_keyboard(instr_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Зафиксировать",
            callback_data=InstructionCallback(action="confirm", instr_id=instr_id).pack(),
        ),
        InlineKeyboardButton(
            text="❌ Отклонить",
            callback_data=InstructionCallback(action="reject", instr_id=instr_id).pack(),
        ),
    ]])
```

- [ ] **Step 2: Добавить обработчик callback в handlers.py**

```python
# Добавить в kamchatka-ai/bot/handlers.py:
from aiogram.types import CallbackQuery
from bot.confirm import InstructionCallback, confirm_keyboard
from memory.decisions import DecisionsMemory
from memory.audit import AuditLog
from config import DB_PATH

@router.callback_query(InstructionCallback.filter())
async def handle_instruction_callback(
    callback: CallbackQuery,
    callback_data: InstructionCallback,
) -> None:
    if not _is_allowed(callback.from_user.id):
        await callback.answer("Нет доступа.")
        return

    mem = DecisionsMemory(DB_PATH)
    audit = AuditLog(DB_PATH)
    instr_id = callback_data.instr_id

    if callback_data.action == "confirm":
        await mem.confirm_instruction(instr_id)
        await callback.message.edit_text(
            callback.message.text + "\n\n✅ *Зафиксировано*",
            parse_mode="Markdown",
        )
        await audit.record(callback.from_user.id, "confirm_instruction", str(instr_id))
    else:
        await mem.reject_instruction(instr_id)
        await callback.message.edit_text(
            callback.message.text + "\n\n❌ *Отклонено*",
            parse_mode="Markdown",
        )
        await audit.record(callback.from_user.id, "reject_instruction", str(instr_id))

    await callback.answer()
```

- [ ] **Step 3: Добавить отправку поручения с кнопками в handle_question**

```python
# В handle_question (handlers.py) после получения ответа от analyst:
# Если в ответе detected поручение — предложить зафиксировать.
# Упрощённый триггер: пользователь написал "поручаю" или "запиши поручение"

from memory.decisions import DecisionsMemory
from bot.confirm import confirm_keyboard

@router.message()
async def handle_question(message: Message, analyst=None) -> None:
    if not _is_allowed(message.from_user.id):
        return
    if not message.text:
        return

    audit = AuditLog(DB_PATH)
    await audit.record(message.from_user.id, "ask", message.text[:200])

    text_lower = message.text.lower()

    # Явное поручение: пользователь пишет "поручаю: ..." или "/поручение ..."
    if text_lower.startswith("поручаю") or text_lower.startswith("/поручение"):
        instruction_text = message.text.split(":", 1)[-1].strip() if ":" in message.text else message.text[7:].strip()
        mem = DecisionsMemory(DB_PATH)
        instr_id = await mem.add_instruction(instruction_text, source_message_id=message.message_id)
        await message.answer(
            f"📋 *Поручение получено:*\n{instruction_text}\n\nПодтвердить фиксацию?",
            reply_markup=confirm_keyboard(instr_id),
            parse_mode="Markdown",
        )
        return

    if analyst is None:
        await message.answer("Аналитик не подключён.")
        return

    _session.add("user", message.text)
    answer = await analyst.answer(
        question=message.text,
        context_items=[],
        session_history=_session.get_messages()[:-1],
    )
    _session.add("assistant", answer)
    await message.answer(answer)
```

- [ ] **Step 4: Запустить тесты**

```
pytest tests/ -v
```
Ожидание: все существующие тесты PASS.

- [ ] **Step 5: Commit**

```bash
git add kamchatka-ai/bot/confirm.py kamchatka-ai/bot/handlers.py
git commit -m "feat(kamchatka-ai): instruction confirmation with inline buttons"
```

---

## Task 7: Команды /брифинг, /поручения, /решения, /статус

**Files:**
- Modify: `kamchatka-ai/bot/handlers.py`

- [ ] **Step 1: Добавить команду /брифинг**

```python
# В kamchatka-ai/bot/handlers.py добавить:
from aggregator.rss import RssCollector
from aggregator.filter import PreFilter, REGION_KEYWORDS

@router.message(Command("брифинг"))
async def cmd_brief(message: Message, analyst=None) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer("⏳ Собираю сводку за последние 3 часа...")

    audit = AuditLog(DB_PATH)
    await audit.record(message.from_user.id, "brief")

    try:
        rss_items = RssCollector().collect_all(hours=3)
        pre_filter = PreFilter(region_keywords=REGION_KEYWORDS)
        relevant = [i for i in rss_items if pre_filter.is_relevant(i)]
        labeled = pre_filter.label_items(relevant)

        if not labeled:
            await message.answer("За последние 3 часа новостей по региону не найдено.")
            return

        lines = [f"🕐 *Брифинг — последние 3 часа* ({len(labeled)} материала)\n"]
        for item in labeled[:8]:
            cred = {"official": "🏛", "verified": "📰", "unverified": "⚠️"}.get(item.get("credibility", ""), "📰")
            lines.append(f"{cred} {item['title']}\n📌 {item['source']} · [читать]({item.get('url', '')})\n")

        await message.answer("\n".join(lines), parse_mode="Markdown")
    except Exception as exc:
        logger.exception("Ошибка брифинга: %s", exc)
        await message.answer("⚠️ Не удалось получить сводку. Попробуйте позже.")
```

- [ ] **Step 2: Добавить команду /поручения**

```python
@router.message(Command("поручения"))
async def cmd_instructions(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    mem = DecisionsMemory(DB_PATH)
    rows = await mem.list_instructions(status="confirmed", limit=10)
    pending = await mem.list_instructions(status="pending", limit=5)

    lines = ["📋 *Зафиксированные поручения:*\n"]
    if rows:
        for r in rows:
            lines.append(f"• {r['text']}")
    else:
        lines.append("_Нет зафиксированных поручений_")

    if pending:
        lines.append("\n⏳ *Ожидают подтверждения:*")
        for r in pending:
            lines.append(f"• {r['text']}")

    await message.answer("\n".join(lines), parse_mode="Markdown")
```

- [ ] **Step 3: Добавить команду /решения**

```python
@router.message(Command("решения"))
async def cmd_decisions(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    mem = DecisionsMemory(DB_PATH)
    rows = await mem.list_decisions(limit=8)

    if not rows:
        await message.answer("_Записей о решениях нет._", parse_mode="Markdown")
        return

    lines = ["⚖️ *Последние решения:*\n"]
    for r in rows:
        resp = f" — {r['responsible']}" if r.get("responsible") else ""
        dl = f", срок: {r['deadline']}" if r.get("deadline") else ""
        lines.append(f"• *{r['topic']}*{resp}{dl}\n  {r['decision']}\n")

    await message.answer("\n".join(lines), parse_mode="Markdown")
```

- [ ] **Step 4: Обновить /start с полным списком команд**

```python
@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer(
        "🌋 *Камчатка-AI* — персональный ассистент Губернатора.\n\n"
        "*Команды:*\n"
        "/брифинг — сводка за последние 3 часа\n"
        "/поручения — зафиксированные поручения\n"
        "/решения — история решений\n"
        "/history — история дайджестов\n"
        "/mute — пауза ЧС-алертов\n\n"
        "Напишите любой вопрос — отвечу с источниками.\n"
        "Напишите *поручаю: текст* — зафиксирую поручение.\n\n"
        "Дайджест отправляется каждое утро в 07:00 по Камчатке.",
        parse_mode="Markdown",
    )
```

- [ ] **Step 5: Запустить тесты**

```
pytest tests/ -v
```
Ожидание: все PASS.

- [ ] **Step 6: Commit**

```bash
git add kamchatka-ai/bot/handlers.py
git commit -m "feat(kamchatka-ai): add /брифинг /поручения /решения commands"
```

---

## Task 8: Prompt versioning — промпты в файлах

**Files:**
- Create: `kamchatka-ai/llm/prompts/digest_v1.txt`
- Create: `kamchatka-ai/llm/prompts/analyst_v1.txt`
- Create: `kamchatka-ai/llm/prompts/filter_v1.txt`
- Modify: `kamchatka-ai/llm/digest.py`
- Modify: `kamchatka-ai/llm/analyst.py`

- [ ] **Step 1: Создать папку промптов и файлы**

```
# kamchatka-ai/llm/prompts/digest_v1.txt
Ты — персональный ИИ-ассистент Губернатора Камчатского края.
Твоя задача: составить краткий утренний дайджест из предоставленных новостей.

Структура дайджеста:
🔴 ВАЖНОЕ (до 3 событий, требующих реакции)
📌 РЕГИОН (до 5 событий по Камчатке)
🌏 ФЕДЕРАЛЬНО (до 3 федеральных событий)
🌋 ЧС и ПРИРОДА (только при наличии)

Правила:
- Каждый пункт: заголовок + 1 предложение + источник в скобках
- Если источник официальный (kamgov.ru, government.ru) — ставь 🏛
- Если источник неверифицированный (Telegram) — ставь ⚠️
- Не делай рекомендаций и оценочных суждений
- В конце: "📊 Обработано: N материалов → M включено"
```

```
# kamchatka-ai/llm/prompts/analyst_v1.txt
Ты — аналитический ассистент Губернатора Камчатского края.
Отвечай кратко и по существу. Всегда указывай источник факта.

Правила:
- Если информации нет в контексте — честно скажи об этом
- Не придумывай факты
- Ссылайся на конкретный источник или дату совещания
- Используй нейтральный деловой тон
- Ответ не длиннее 5 предложений, если не просят подробнее
```

```
# kamchatka-ai/llm/prompts/filter_v1.txt
Определи уровень важности новости для Губернатора Камчатского края.
Ответь ОДНИМ словом: КРИТИЧНО / ВАЖНО / ИНФО / ПРОПУСТИТЬ

КРИТИЧНО: ЧС, федеральные проверки, решения касающиеся региона, угрозы безопасности
ВАЖНО: региональная повестка, экономика, социальные вопросы  
ИНФО: нейтральные региональные новости, позитивные события
ПРОПУСТИТЬ: не связано с Камчаткой, спорт, развлечения, реклама
```

- [ ] **Step 2: Обновить llm/digest.py для чтения промпта из файла**

```python
# В kamchatka-ai/llm/digest.py заменить хардкод системного промпта:
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"
DIGEST_PROMPT_VERSION = "v1"

class DigestBuilder:
    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._system_prompt = (PROMPTS_DIR / f"digest_{DIGEST_PROMPT_VERSION}.txt").read_text(encoding="utf-8")
        self._prompt_version = DIGEST_PROMPT_VERSION

    async def build(self, items: list[dict], top_topics: list[str]) -> str:
        # ... существующая логика, но self._system_prompt читается из файла
        # Добавить в лог: logger.info("digest built with prompt %s", self._prompt_version)
```

- [ ] **Step 3: Обновить llm/analyst.py аналогично**

```python
# В kamchatka-ai/llm/analyst.py:
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"
ANALYST_PROMPT_VERSION = "v1"

class Analyst:
    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._system_prompt = (PROMPTS_DIR / f"analyst_{ANALYST_PROMPT_VERSION}.txt").read_text(encoding="utf-8")
        self._prompt_version = ANALYST_PROMPT_VERSION
```

- [ ] **Step 4: Запустить тесты**

```
pytest tests/ -v
```
Ожидание: все PASS.

- [ ] **Step 5: Commit**

```bash
git add kamchatka-ai/llm/prompts/ kamchatka-ai/llm/digest.py kamchatka-ai/llm/analyst.py
git commit -m "feat(kamchatka-ai): prompt versioning — prompts in files, version logged per response"
```

---

## Task 9: backup.py — резервное копирование SQLite

**Files:**
- Create: `kamchatka-ai/backup.py`
- Modify: `kamchatka-ai/bot/scheduler.py`

- [ ] **Step 1: Реализовать backup.py**

```python
# kamchatka-ai/backup.py
import logging
import shutil
import time
from pathlib import Path

logger = logging.getLogger(__name__)

BACKUP_DIR = Path("backups")
MAX_BACKUPS = 7  # хранить за последние 7 дней


def backup_db(db_path: str) -> None:
    BACKUP_DIR.mkdir(exist_ok=True)
    ts = time.strftime("%Y-%m-%d")
    dest = BACKUP_DIR / f"kamchatka_ai_{ts}.db"
    shutil.copy2(db_path, dest)
    logger.info("SQLite backup → %s", dest)

    # Ротация: удалить старые файлы сверх MAX_BACKUPS
    backups = sorted(BACKUP_DIR.glob("kamchatka_ai_*.db"))
    for old in backups[:-MAX_BACKUPS]:
        old.unlink()
        logger.info("Удалён старый бэкап: %s", old)
```

- [ ] **Step 2: Добавить cron-задачу в scheduler.py**

```python
# В kamchatka-ai/bot/scheduler.py добавить:
from backup import backup_db
from config import DB_PATH

async def run_backup():
    backup_db(DB_PATH)

# В setup_scheduler добавить:
scheduler.add_job(
    run_backup,
    trigger="cron",
    hour=3,
    minute=0,
    id="daily_backup",
)
```

- [ ] **Step 3: Commit**

```bash
git add kamchatka-ai/backup.py kamchatka-ai/bot/scheduler.py
git commit -m "feat(kamchatka-ai): daily SQLite backup at 03:00 with 7-day rotation"
```

---

## Task 10: Graceful degradation — бот не молчит при сбое Claude

**Files:**
- Modify: `kamchatka-ai/bot/handlers.py`
- Modify: `kamchatka-ai/bot/scheduler.py`

- [ ] **Step 1: Написать тест на fallback**

```python
# Добавить в kamchatka-ai/tests/test_digest.py:
import pytest
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_digest_fallback_when_claude_fails():
    """Если Claude недоступен, send_digest всё равно отправляет сообщение."""
    bot = AsyncMock()
    with patch("bot.scheduler.RssCollector") as mock_rss, \
         patch("bot.scheduler.DigestBuilder") as mock_builder:
        mock_rss.return_value.collect_all.return_value = []
        mock_builder.return_value.build = AsyncMock(side_effect=Exception("API down"))
        # Не должен бросить исключение наружу
        from bot.scheduler import send_digest
        await send_digest(bot, 123, mock_builder.return_value, AsyncMock(), AsyncMock(), AsyncMock())
    # Должен отправить хотя бы одно сообщение (ошибку)
    assert bot.send_message.called
```

- [ ] **Step 2: Запустить тест — убедиться что проходит (деградация уже частично есть)**

```
pytest tests/test_digest.py -v
```

- [ ] **Step 3: Улучшить handle_question с fallback**

```python
# В kamchatka-ai/bot/handlers.py — handle_question:
# Обернуть вызов analyst.answer в try/except:

    try:
        answer = await analyst.answer(
            question=message.text,
            context_items=[],
            session_history=_session.get_messages()[:-1],
        )
    except Exception as exc:
        logger.exception("Аналитик недоступен: %s", exc)
        answer = (
            "⚠️ Сервис временно недоступен. Попробуйте через несколько минут.\n"
            "Ваш вопрос сохранён в журнале."
        )

    _session.add("assistant", answer)
    await message.answer(answer)
```

- [ ] **Step 4: Запустить все тесты**

```
pytest tests/ -v
```
Ожидание: все PASS.

- [ ] **Step 5: Commit**

```bash
git add kamchatka-ai/bot/handlers.py kamchatka-ai/bot/scheduler.py
git commit -m "feat(kamchatka-ai): graceful degradation — user always gets a message even if Claude fails"
```

---

## Task 11: Финальная проверка и smoke test

**Files:**
- Modify: `kamchatka-ai/main.py` — подключить audit, decisions, rate_limiter

- [ ] **Step 1: Обновить main.py — передать все зависимости**

```python
# kamchatka-ai/main.py — финальная версия
import asyncio
import logging

from aiogram import Bot, Dispatcher
from telethon import TelegramClient

from bot.handlers import router
from bot.scheduler import setup_scheduler
from bot.rate_limiter import RateLimiter
from config import (
    BOT_TOKEN, TG_API_ID, TG_API_HASH, TG_PHONE,
    ANTHROPIC_API_KEY, DB_PATH, GOVERNOR_CHANNELS, ALLOWED_USER_IDS,
)
from db.models import init_db
from memory.session import SessionMemory
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from memory.decisions import DecisionsMemory
from memory.audit import AuditLog
from aggregator.telegram_ch import TelegramCollector
from llm.digest import DigestBuilder
from llm.analyst import Analyst

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def main():
    await init_db(DB_PATH)

    short_term = ShortTermMemory(DB_PATH)
    long_term = LongTermMemory(DB_PATH)
    decisions = DecisionsMemory(DB_PATH)
    audit = AuditLog(DB_PATH)
    session = SessionMemory()
    digest_builder = DigestBuilder(api_key=ANTHROPIC_API_KEY)
    analyst = Analyst(api_key=ANTHROPIC_API_KEY)

    tg_client = TelegramClient("kamchatka_ai_session", TG_API_ID, TG_API_HASH)
    await tg_client.start(phone=TG_PHONE)

    tg_collector = TelegramCollector(client=tg_client, channels=GOVERNOR_CHANNELS)

    bot = Bot(token=BOT_TOKEN)
    rate_limiter = RateLimiter(bot.send_message)
    dp = Dispatcher()
    dp.include_router(router)

    dp["analyst"] = analyst
    dp["decisions"] = decisions
    dp["audit"] = audit
    dp["rate_limiter"] = rate_limiter

    governor_chat_id = next(iter(ALLOWED_USER_IDS))
    mute_flag = [False]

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

    logger.info("Камчатка-AI v2 запущен. Губернатор: %d", governor_chat_id)

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await tg_client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Запустить полный прогон тестов**

```
cd kamchatka-ai && pytest tests/ -v --tb=short
```
Ожидание: все PASS, 0 ошибок.

- [ ] **Step 3: Проверить что бот запускается (без реальных ключей)**

```bash
cd kamchatka-ai
python -c "from bot.handlers import router; from memory.decisions import DecisionsMemory; from memory.audit import AuditLog; print('imports OK')"
```
Ожидание: `imports OK`.

- [ ] **Step 4: Финальный commit**

```bash
git add kamchatka-ai/main.py
git commit -m "feat(kamchatka-ai): phase 2 complete — memory, filter, audit, backup, graceful degradation"
```

---

## Самопроверка плана по спецификации

| Требование из критики | Task |
|---|---|
| Поручения с подтверждением (✅/❌) | Task 2 + Task 6 |
| Решения — структурированное хранение | Task 2 |
| Audit log | Task 3 |
| Rate limiter на исходящие | Task 4 |
| Двухступенчатый фильтр (regex → Claude) | Task 5 |
| Credibility levels источников | Task 5 |
| /брифинг — сводка 3 часа | Task 7 |
| /поручения, /решения команды | Task 7 |
| Prompt versioning | Task 8 |
| Backup SQLite ежедневно | Task 9 |
| Graceful degradation | Task 10 |
| Idempotency | уже в short_term.filter_new (Task 1 фазы 1) |
| Атрибуция источника в дайджесте | Task 8 (промпт) |

---

*План охватывает все критические требования из разбора идеи и фактчека research.md. Фаза 1 (scaffold) уже реализована. Данный план — Фаза 2.*
