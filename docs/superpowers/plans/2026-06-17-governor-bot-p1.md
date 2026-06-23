# Губернатор-бот P1 — История, Аналитика, Алерты

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Добавить в работающий бот @AvachaKam_bot три P1-функции: хранение репутационных оценок в истории дайджестов, команды `/неделя` и `/история`, автоматический алерт при резком росте негатива.

**Architecture:** Расширить `storage.py` (добавить `reputation_score` в `digest_history`, новые query-функции), добавить `analytics.py` с чистой логикой недельной статистики (легко тестировать), дополнить `bot.py` тремя новыми командами и логикой алерта. Все новые единицы логики покрыты тестами без Telegram.

**Tech Stack:** Python 3.10+, sqlite3, python-telegram-bot v21, pytest (уже установлены)

---

## Контекст кодовой базы

Проект: `c:\Users\Мария Григорьевна\OneDrive\Документы\neuro-agent\governor-bot\`

Важные детали перед началом:
- Русские команды регистрируются через `MessageHandler(filters.Regex(...))`, **не** `CommandHandler`
- В списке `russian_commands` в `main()` более длинные паттерны должны идти **раньше** коротких (`/история` перед возможными пересечениями)
- `storage.py` использует `get_db()` как контекстный менеджер — следовать этому паттерну
- Дайджест генерируется в `_generate_digest()`, репутация считается через `analyzer.calculate_reputation(analyzed)` → `{"score": int, "positive": int, "negative": int, "neutral": int, "total": int}`
- `storage.save_digest(date, content)` уже вызывается в `_send_digest_to_governor` на строке 69

---

## Структура файлов

| Файл | Действие | Что меняем |
|------|----------|-----------|
| `governor-bot/storage.py` | Изменить | Добавить `reputation_score` в схему, `get_digest_history()`, `get_digest_by_date()`, обновить `save_digest()` |
| `governor-bot/analytics.py` | Создать | Чистая логика: `weekly_stats()`, `should_alert()` |
| `governor-bot/bot.py` | Изменить | Добавить `cmd_week`, `cmd_history`, алерт в `_send_digest_to_governor`, зарегистрировать команды |
| `governor-bot/tests/test_storage_p1.py` | Создать | Тесты новых функций storage |
| `governor-bot/tests/test_analytics.py` | Создать | Тесты analytics.py |

---

## Task 1: Storage — reputation_score и функции истории (TDD)

**Files:**
- Modify: `governor-bot/storage.py`
- Create: `governor-bot/tests/test_storage_p1.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_storage_p1.py`**

```python
import pytest
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import storage


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(storage, "DB_PATH", db_path)
    storage.init_db()
    yield
    # cleanup automatic via tmp_path


def test_save_digest_with_score_stores_score():
    storage.save_digest("2026-06-17", "Дайджест текст", score=72)
    rows = storage.get_digest_history(days=7)
    assert len(rows) == 1
    assert rows[0]["reputation_score"] == 72


def test_save_digest_without_score_stores_none():
    storage.save_digest("2026-06-17", "Дайджест текст")
    rows = storage.get_digest_history(days=7)
    assert rows[0]["reputation_score"] is None


def test_get_digest_history_returns_last_n_days():
    today = date.today()
    for i in range(10):
        d = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        storage.save_digest(d, f"Дайджест {i}", score=60 + i)
    rows = storage.get_digest_history(days=7)
    assert len(rows) == 7


def test_get_digest_history_ordered_newest_first():
    storage.save_digest("2026-06-15", "Старый", score=50)
    storage.save_digest("2026-06-17", "Новый", score=70)
    rows = storage.get_digest_history(days=30)
    assert rows[0]["date"] == "2026-06-17"
    assert rows[1]["date"] == "2026-06-15"


def test_get_digest_history_empty_when_no_data():
    rows = storage.get_digest_history(days=7)
    assert rows == []


def test_get_digest_by_date_returns_correct_row():
    storage.save_digest("2026-06-17", "Нужный дайджест", score=68)
    storage.save_digest("2026-06-16", "Другой дайджест", score=55)
    row = storage.get_digest_by_date("2026-06-17")
    assert row is not None
    assert row["content"] == "Нужный дайджест"
    assert row["reputation_score"] == 68


def test_get_digest_by_date_returns_none_if_not_found():
    row = storage.get_digest_by_date("2026-01-01")
    assert row is None
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_storage_p1.py -v
```

Ожидаемый результат: ошибки вида `TypeError: save_digest() takes 2 positional arguments` или `AttributeError: module 'storage' has no attribute 'get_digest_history'`

- [ ] **Step 3: Добавить `DB_PATH` константу и обновить `storage.py`**

Прочитать текущий `storage.py`. Найти строку `def get_db():` и убедиться что путь к БД извлекается из `config`. Добавить модульную константу для тестирования и обновить схему и функции.

В начало файла (после импортов) добавить:

```python
from pathlib import Path

DB_PATH = str(Path(__file__).resolve().parent / "governor_bot.db")
```

Обновить `get_db()` чтобы использовал `DB_PATH`:

```python
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return contextlib.closing(conn)
```

*(Если `get_db` уже использует путь из конфига — добавить `DB_PATH` как override для тестов через `monkeypatch`)*

- [ ] **Step 4: Обновить схему в `init_db()` — добавить `reputation_score` в `digest_history`**

Найти блок `CREATE TABLE IF NOT EXISTS digest_history` и заменить на:

```python
CREATE TABLE IF NOT EXISTS digest_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    content TEXT NOT NULL,
    reputation_score INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Добавить миграцию сразу после `executescript` (для существующих БД без колонки):

```python
# migration: add reputation_score if missing
try:
    with get_db() as conn:
        conn.execute("ALTER TABLE digest_history ADD COLUMN reputation_score INTEGER")
except Exception:
    pass  # column already exists
```

- [ ] **Step 5: Обновить `save_digest` и добавить новые функции**

Заменить `save_digest`:

```python
def save_digest(date: str, content: str, score: int = None):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO digest_history (date, content, reputation_score) VALUES (?, ?, ?)",
            (date, content, score)
        )
```

Добавить в конец `storage.py`:

```python
def get_digest_history(days: int = 7) -> list[dict]:
    from datetime import date, timedelta
    cutoff = (date.today() - timedelta(days=days)).strftime("%Y-%m-%d")
    with get_db() as conn:
        rows = conn.execute(
            "SELECT date, content, reputation_score, created_at "
            "FROM digest_history WHERE date >= ? ORDER BY date DESC",
            (cutoff,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_digest_by_date(date_str: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT date, content, reputation_score, created_at "
            "FROM digest_history WHERE date = ? ORDER BY created_at DESC LIMIT 1",
            (date_str,)
        ).fetchone()
    return dict(row) if row else None
```

- [ ] **Step 6: Прогнать тесты — все 7 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_storage_p1.py -v
```

Ожидаемый результат: `7 passed`

- [ ] **Step 7: Убедиться что старые тесты не сломались**

```bash
cd governor-bot
python -m pytest tests/test_storage.py -v
```

Ожидаемый результат: все тесты проходят

- [ ] **Step 8: Коммит**

```bash
git add governor-bot/storage.py governor-bot/tests/test_storage_p1.py
git commit -m "feat(governor-bot): add digest history with reputation score"
```

---

## Task 2: Analytics — чистая логика недельной статистики и алертов (TDD)

**Files:**
- Create: `governor-bot/analytics.py`
- Create: `governor-bot/tests/test_analytics.py`

- [ ] **Step 1: Написать тесты `governor-bot/tests/test_analytics.py`**

```python
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analytics import weekly_stats, should_alert, format_week_message


HISTORY_7_DAYS = [
    {"date": "2026-06-17", "reputation_score": 72},
    {"date": "2026-06-16", "reputation_score": 68},
    {"date": "2026-06-15", "reputation_score": 65},
    {"date": "2026-06-14", "reputation_score": 70},
    {"date": "2026-06-13", "reputation_score": 55},
    {"date": "2026-06-12", "reputation_score": 60},
    {"date": "2026-06-11", "reputation_score": 75},
]


def test_weekly_stats_returns_dict():
    result = weekly_stats(HISTORY_7_DAYS)
    assert isinstance(result, dict)


def test_weekly_stats_average_score():
    result = weekly_stats(HISTORY_7_DAYS)
    expected_avg = round(sum(r["reputation_score"] for r in HISTORY_7_DAYS) / len(HISTORY_7_DAYS))
    assert result["average_score"] == expected_avg


def test_weekly_stats_best_day():
    result = weekly_stats(HISTORY_7_DAYS)
    assert result["best_day"]["date"] == "2026-06-11"
    assert result["best_day"]["score"] == 75


def test_weekly_stats_worst_day():
    result = weekly_stats(HISTORY_7_DAYS)
    assert result["worst_day"]["date"] == "2026-06-13"
    assert result["worst_day"]["score"] == 55


def test_weekly_stats_trend_positive():
    # последние дни лучше первых → тренд ↗️
    history = [
        {"date": "2026-06-17", "reputation_score": 80},
        {"date": "2026-06-16", "reputation_score": 70},
        {"date": "2026-06-15", "reputation_score": 60},
    ]
    result = weekly_stats(history)
    assert result["trend"] > 0


def test_weekly_stats_trend_negative():
    history = [
        {"date": "2026-06-17", "reputation_score": 50},
        {"date": "2026-06-16", "reputation_score": 65},
        {"date": "2026-06-15", "reputation_score": 80},
    ]
    result = weekly_stats(history)
    assert result["trend"] < 0


def test_weekly_stats_empty_list():
    result = weekly_stats([])
    assert result["average_score"] is None
    assert result["best_day"] is None
    assert result["worst_day"] is None


def test_should_alert_triggers_on_big_drop():
    assert should_alert(today_score=45, yesterday_score=72) is True


def test_should_alert_no_trigger_on_small_drop():
    assert should_alert(today_score=65, yesterday_score=72) is False


def test_should_alert_no_trigger_when_improving():
    assert should_alert(today_score=80, yesterday_score=60) is False


def test_should_alert_no_trigger_when_no_yesterday():
    assert should_alert(today_score=45, yesterday_score=None) is False


def test_format_week_message_returns_string():
    stats = weekly_stats(HISTORY_7_DAYS)
    msg = format_week_message(HISTORY_7_DAYS, stats)
    assert isinstance(msg, str)
    assert len(msg) > 50


def test_format_week_message_contains_average():
    stats = weekly_stats(HISTORY_7_DAYS)
    msg = format_week_message(HISTORY_7_DAYS, stats)
    assert str(stats["average_score"]) in msg
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd governor-bot
python -m pytest tests/test_analytics.py -v
```

Ожидаемый результат: `ModuleNotFoundError: No module named 'analytics'`

- [ ] **Step 3: Создать `governor-bot/analytics.py`**

```python
def weekly_stats(history: list[dict]) -> dict:
    scored = [r for r in history if r.get("reputation_score") is not None]
    if not scored:
        return {"average_score": None, "best_day": None, "worst_day": None, "trend": 0, "count": 0}

    scores = [r["reputation_score"] for r in scored]
    avg = round(sum(scores) / len(scores))
    best = max(scored, key=lambda r: r["reputation_score"])
    worst = min(scored, key=lambda r: r["reputation_score"])

    # Тренд: разница между средним последних 3 дней и средним первых 3 (history ordered newest first)
    recent = [r["reputation_score"] for r in scored[:3]]
    older = [r["reputation_score"] for r in scored[-3:]]
    trend = round(sum(recent) / len(recent) - sum(older) / len(older)) if len(scored) >= 2 else 0

    return {
        "average_score": avg,
        "best_day": {"date": best["date"], "score": best["reputation_score"]},
        "worst_day": {"date": worst["date"], "score": worst["reputation_score"]},
        "trend": trend,
        "count": len(scored),
    }


def should_alert(today_score: int, yesterday_score: int | None, threshold: int = 15) -> bool:
    if yesterday_score is None:
        return False
    return (yesterday_score - today_score) >= threshold


def format_week_message(history: list[dict], stats: dict) -> str:
    if stats["average_score"] is None:
        return "📊 *Аналитика за неделю*\n\nДанных пока недостаточно — дайджест должен выходить хотя бы несколько дней."

    avg = stats["average_score"]
    trend = stats["trend"]
    trend_str = f"↗️ +{trend}%" if trend > 0 else (f"↘️ {trend}%" if trend < 0 else "→ без изменений")
    avg_emoji = "🟢" if avg >= 60 else ("🔴" if avg < 40 else "⚪")

    lines = [
        "📊 *АНАЛИТИКА ЗА 7 ДНЕЙ*\n",
        f"{avg_emoji} Средняя репутация: *{avg}%*",
        f"Тренд: {trend_str}\n",
        "*Репутация по дням:*",
    ]
    for row in sorted(history, key=lambda r: r["date"]):
        score = row.get("reputation_score")
        if score is None:
            continue
        emoji = "🟢" if score >= 60 else ("🔴" if score < 40 else "⚪")
        # Форматируем дату: "2026-06-17" → "17 июн"
        try:
            from datetime import datetime
            dt = datetime.strptime(row["date"], "%Y-%m-%d")
            months = ["янв","фев","мар","апр","май","июн","июл","авг","сен","окт","ноя","дек"]
            date_label = f"{dt.day} {months[dt.month - 1]}"
        except Exception:
            date_label = row["date"]
        lines.append(f"  {date_label}: {emoji} {score}%")

    if stats["best_day"]:
        lines.append(f"\n🏆 Лучший день: {stats['best_day']['date']} ({stats['best_day']['score']}%)")
    if stats["worst_day"]:
        lines.append(f"⚠️ Сложный день: {stats['worst_day']['date']} ({stats['worst_day']['score']}%)")

    return "\n".join(lines)
```

- [ ] **Step 4: Прогнать тесты — все 13 должны пройти**

```bash
cd governor-bot
python -m pytest tests/test_analytics.py -v
```

Ожидаемый результат: `13 passed`

- [ ] **Step 5: Коммит**

```bash
git add governor-bot/analytics.py governor-bot/tests/test_analytics.py
git commit -m "feat(governor-bot): add weekly analytics and alert logic"
```

---

## Task 3: Bot — команды /неделя, /история и алерт

**Files:**
- Modify: `governor-bot/bot.py`

- [ ] **Step 1: Добавить импорт `analytics` в начало `bot.py`**

Найти блок импортов в начале `bot.py` и добавить:

```python
import analytics
```

- [ ] **Step 2: Обновить `_send_digest_to_governor` — передавать `score` и проверять алерт**

Найти функцию `_send_digest_to_governor` (строки ~98–105). Заменить на:

```python
async def _send_digest_to_governor(bot, chat_id: int):
    await bot.send_message(chat_id=chat_id, text="⏳ Готовлю дайджест, это займёт около минуты...")
    try:
        digest, score = await _generate_digest()

        # Алерт при резком росте негатива
        history = storage.get_digest_history(days=2)
        yesterday_score = history[1]["reputation_score"] if len(history) >= 2 else None
        if analytics.should_alert(today_score=score, yesterday_score=yesterday_score):
            alert_text = (
                f"⚠️ *РЕПУТАЦИОННЫЙ АЛЕРТ*\n\n"
                f"Резкий рост негатива!\n"
                f"Вчера: {yesterday_score}% позитив\n"
                f"Сегодня: {score}% позитив\n"
                f"Изменение: {score - yesterday_score}%\n\n"
                f"Рекомендую проверить /негатив"
            )
            await bot.send_message(chat_id=chat_id, text=alert_text, parse_mode=ParseMode.MARKDOWN)

        await _safe_send(bot, chat_id, digest)
    except Exception as e:
        await bot.send_message(chat_id=chat_id, text=f"⚠️ Ошибка при формировании дайджеста: {e}")
```

- [ ] **Step 3: Обновить `_generate_digest` — возвращать `(digest_text, score)`**

Найти функцию `_generate_digest` (строки ~38–73). Изменить return и вызов `save_digest`:

```python
async def _generate_digest() -> tuple[str, int]:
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

    regional = [i for i in (rss_items + tg_items) if i.get("type") in ("regional", "telegram")]
    federal = [i for i in rss_items if i.get("type") == "federal"]
    all_items = regional[:22] + federal[:13] + yt_items[:5]
    logging.info(f"Collected {len(rss_items + yt_items + tg_items)} items, "
                 f"selected {len(all_items)} for analysis")

    analyzed = analyzer.analyze_items(all_items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    reputation = analyzer.calculate_reputation(analyzed)
    score = reputation["score"]
    saved = storage.get_saved_items(unincluded_only=True)
    digest = digest_builder.build_digest(analyzed, weather, reputation, saved, cfg["governor"]["name"])
    storage.save_digest(datetime.now().strftime("%Y-%m-%d"), digest, score=score)
    storage.mark_saved_items_included()
    return digest, score
```

- [ ] **Step 4: Обновить `cmd_morning` — использовать новую сигнатуру**

Найти `cmd_morning` и убедиться что вызов `_send_digest_to_governor` не изменился (он не распаковывает tuple):

```python
async def cmd_morning(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_digest_to_governor(context.bot, update.effective_chat.id)
```

*(Это уже правильно — изменений не нужно)*

- [ ] **Step 5: Добавить `cmd_week` в `bot.py`**

Добавить новую функцию после `cmd_reputation`:

```python
async def cmd_week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history = storage.get_digest_history(days=7)
    stats = analytics.weekly_stats(history)
    text = analytics.format_week_message(history, stats)
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
```

- [ ] **Step 6: Добавить `cmd_history` в `bot.py`**

Добавить после `cmd_week`:

```python
async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if args:
        date_str = args[0]
        row = storage.get_digest_by_date(date_str)
        if not row:
            await update.message.reply_text(f"Дайджест за {date_str} не найден.")
            return
        header = f"📅 *Дайджест за {date_str}*\n\n"
        await _safe_send(update.effective_chat.id if hasattr(update, 'effective_chat') else None,
                         header + row["content"])
        return

    # Без аргумента — показать список последних 7 дайджестов
    history = storage.get_digest_history(days=7)
    if not history:
        await update.message.reply_text("История дайджестов пуста.")
        return
    lines = ["📅 *История дайджестов:*\n"]
    for row in history:
        score = row.get("reputation_score")
        score_str = f" — {score}% позитив" if score is not None else ""
        lines.append(f"• {row['date']}{score_str} → /история {row['date']}")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)
```

- [ ] **Step 7: Исправить `cmd_history` — использовать правильный `_safe_send`**

Заменить вызов `_safe_send` в `cmd_history` на корректный:

```python
async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if args:
        date_str = args[0]
        row = storage.get_digest_by_date(date_str)
        if not row:
            await update.message.reply_text(f"Дайджест за {date_str} не найден.")
            return
        header = f"📅 *Дайджест за {date_str}*\n\n"
        await _safe_send(context.bot, update.effective_chat.id, header + row["content"])
        return

    history = storage.get_digest_history(days=7)
    if not history:
        await update.message.reply_text("История дайджестов пуста.")
        return
    lines = ["📅 *История дайджестов:*\n"]
    for row in history:
        score = row.get("reputation_score")
        score_str = f" — {score}% позитив" if score is not None else ""
        lines.append(f"• {row['date']}{score_str} → /история {row['date']}")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)
```

- [ ] **Step 8: Зарегистрировать новые команды в `main()`**

Найти список `russian_commands` в `main()` и добавить новые записи. ВАЖНО: `/история` перед `/помощь` не важно, но убедиться что порядок не конфликтует:

```python
russian_commands = [
    (r"^/помощь", cmd_help),
    (r"^/утро", cmd_morning),
    (r"^/сейчас", cmd_now),
    (r"^/тема", cmd_topic),
    (r"^/репутация", cmd_reputation),
    (r"^/негатив", cmd_negative),
    (r"^/неделя", cmd_week),           # НОВОЕ
    (r"^/история", cmd_history),       # НОВОЕ
    (r"^/добавить_канал", cmd_add_channel),
    (r"^/удалить_канал", cmd_remove_channel),
    (r"^/мои_каналы", cmd_my_channels),
    (r"^/время_сейчас", cmd_current_time),
    (r"^/сохранённое", cmd_saved),
    (r"^/добавить", cmd_save),
    (r"^/время", cmd_set_time),
]
```

- [ ] **Step 9: Обновить `/помощь` — добавить новые команды**

Найти `cmd_help` и добавить в секцию аналитики:

```python
"*Аналитика:*\n"
"/тема слово — новости по теме (пример: /тема рыба)\n"
"/репутация — репутационный счёт края\n"
"/неделя — аналитика за 7 дней\n"          # НОВОЕ
"/история — прошлые дайджесты\n\n"         # НОВОЕ
```

- [ ] **Step 10: Запустить все тесты**

```bash
cd governor-bot
python -m pytest tests/ -v
```

Ожидаемый результат: все тесты проходят (37 старых + 7 + 13 = 57 тестов)

- [ ] **Step 11: Проверить импорт без ошибок**

```bash
cd governor-bot
python -c "import bot; print('OK')"
```

Ожидаемый результат: `OK`

- [ ] **Step 12: Коммит**

```bash
git add governor-bot/bot.py
git commit -m "feat(governor-bot): add /неделя, /история commands and reputation alert"
```

---

## Task 4: Деплой на VPS

> Выполняется на VPS-сервере через SSH. Новый код уже на GitHub — нужно только обновить сервер.

- [ ] **Step 1: Подключиться к VPS по SSH**

```bash
ssh user@ВАШ-IP
```

- [ ] **Step 2: Обновить код**

```bash
cd /path/to/governor-bot  # путь на сервере
git pull origin protokol
```

- [ ] **Step 3: Перезапустить сервис**

```bash
sudo systemctl restart avacha
sudo systemctl status avacha
```

Ожидаемый результат: `Active: active (running)`

- [ ] **Step 4: Проверить в Telegram**

Написать `/неделя` — должна прийти аналитика.
Написать `/история` — должен прийти список дайджестов.

---

## Итог

После выполнения Tasks 1–3:

```
governor-bot/
├── storage.py          ✅ + reputation_score, get_digest_history, get_digest_by_date
├── analytics.py        ✅ НОВЫЙ: weekly_stats, should_alert, format_week_message
├── bot.py              ✅ + /неделя, /история, алерт при -15%
└── tests/
    ├── test_storage_p1.py   ✅ 7 тестов
    └── test_analytics.py   ✅ 13 тестов
```

**Новые команды:**
- `/неделя` — репутация по дням, средняя, тренд, лучший/худший день
- `/история` — список последних 7 дайджестов с репутацией
- `/история 2026-06-17` — полный текст конкретного дайджеста
- **Алерт** — автоматически при падении репутации ≥ 15% за сутки
