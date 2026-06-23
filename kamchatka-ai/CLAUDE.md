# Камчатка-AI — контекст для агента

Персональный ИИ-ассистент Губернатора Камчатского края в Telegram. Единственный пользователь — Губернатор (whitelist по Telegram user_id). Каждое утро в 07:00 по Камчатке отправляет структурированный дайджест (СРОЧНО / РЕГИОН / ФЕДЕРАЛЬНО) из Telegram-каналов, RSS и федеральных СМИ. При землетрясении M4.5+ или цунами — мгновенный алерт. В диалоге отвечает на вопросы с источниками и фиксирует поручения.

**Спецификация:** `docs/superpowers/specs/2026-06-22-governor-ai-assistant.md`
**Фаза 2 план:** `docs/superpowers/plans/2026-06-21-kamchatka-ai-phase2.md`

---

## Структура проекта

```
kamchatka-ai/
├── main.py                    # Точка входа: aiogram 3 + Telethon + APScheduler
├── config.py                  # .env → константы, whitelist, USGS bbox
├── .env.example               # Шаблон переменных окружения
├── requirements.txt
│
├── aggregator/
│   ├── rss.py                 # feedparser: региональные + федеральные RSS
│   ├── telegram_ch.py         # Telethon: чтение TG-каналов
│   └── emergency.py           # USGS GeoJSON API: землетрясения, цунами
│
├── bot/
│   ├── handlers.py            # Команды (/start, /mute, /history) + свободный Q&A
│   ├── scheduler.py           # APScheduler: дайджест 07:00 + ЧС-проверка каждые 3 мин
│   └── alerts.py              # Форматирование ЧС-алертов
│
├── llm/
│   ├── digest.py              # Claude: суммаризация → структурированный дайджест
│   ├── analyst.py             # Claude: ответы на вопросы с источниками
│   └── alert.py               # Claude: классификация важности ЧС
│
├── memory/
│   ├── session.py             # SessionMemory: скользящее окно диалога (20 сообщ.)
│   ├── short_term.py          # SQLite: seen_items (дедупликация по хешу)
│   └── long_term.py           # SQLite: profile JSON + topic_counters
│
├── db/
│   └── models.py              # init_db: CREATE TABLE seen_items/digests/alerts/topic_counters
│
├── deploy/
│   └── kamchatka-ai.service   # systemd unit (VPS)
├── deploy_to_vps.py           # rsync + ssh restart
└── tests/
    ├── test_db.py
    ├── test_memory.py
    ├── test_aggregator.py
    ├── test_emergency.py
    └── test_digest.py
```

---

## Tech Stack

| Слой | Технология | Назначение |
|---|---|---|
| Бот | aiogram 3.x + Dispatcher | Handlers, роутер, polling |
| Планировщик | APScheduler 3.x | Дайджест 07:00 UTC+12, ЧС каждые 3 мин |
| TG-каналы | Telethon 1.39 (User API) | Чтение чужих каналов (не Bot API) |
| RSS | feedparser 6.0 | Региональные + ТАСС/РИА/Interfax |
| ЧС | USGS GeoJSON API (без ключа) | Землетрясения, bbox Камчатки |
| LLM | Claude claude-sonnet-4-6 (Anthropic API) | Дайджест, Q&A, классификация |
| БД | SQLite + aiosqlite | 4 таблицы, 1 пользователь |
| Деплой | VPS + systemd | Аналогично governor-bot (АВАЧА) |

---

## Архитектура

```
Губернатор (Telegram)
        │ команды / вопросы
        ▼
   bot/handlers.py (aiogram 3 Router)
        │
   ┌────┴──────────────────────────────┐
   │  APScheduler (bot/scheduler.py)   │
   │  07:00 → digest_job               │
   │  */3min → emergency_job           │
   └────┬──────────────────────────────┘
        │
   ┌────▼────────────────┐    ┌─────────────────┐
   │  aggregator/        │    │  USGS GeoJSON   │
   │  rss.py + tg.py     │    │  emergency.py   │
   └────┬────────────────┘    └────────┬────────┘
        │ raw items                    │ M4.5+
        ▼                             ▼
   memory/short_term.py          bot/alerts.py
   (дедупликация хеш)            (форматирование)
        │ новые items
        ▼
   llm/digest.py ← Claude API
        │ структурированный текст
        ▼
   bot → send → Губернатор
        │
        ▼
   db/models.py (SQLite)
   seen_items | digests | alerts | topic_counters
```

---

## 5 ключевых решений

| # | Решение | Почему |
|---|---|---|
| 1 | **aiogram 3** вместо python-telegram-bot | Нативный async, лучше для APScheduler + Telethon в одном event loop |
| 2 | **Telethon User API** для TG-каналов | Bot API не читает чужие каналы; нужен .session файл реального аккаунта |
| 3 | **SQLite** для одного пользователя | PostgreSQL избыточен; aiosqlite не блокирует event loop |
| 4 | **USGS GeoJSON** (прямой API) | Надёжный бесплатный источник без auth; bbox ограничивает Камчатку (lat 50-64, lon 158-170) |
| 5 | **Graceful degradation**: Claude недоступен → дайджест без AI | Пользователь всегда получает сообщение, даже при сбое LLM |

---

## Тестирование

```bash
cd kamchatka-ai && pytest tests/ -v          # все тесты
pytest tests/test_db.py -v                   # только БД
pytest tests/ --cov=. --cov-report=term      # покрытие
```

**Чек-лист перед деплоем:**
- [ ] `pytest tests/ -v` — все зелёные
- [ ] `.env` заполнен (все ключи проверены)
- [ ] Telethon-сессия активна (`kamchatka_ai_session.session` присутствует)
- [ ] `python -c "from bot.handlers import router; print('OK')"` — импорты ОК

**Статус тестов:** базовые (`test_db`, `test_memory`, `test_aggregator`, `test_emergency`, `test_digest`). Фаза 2 добавит: `test_filter`, `test_decisions`, `test_audit`, `test_rate_limiter`.

---

## Документация

| Файл | Содержит | Когда обновлять |
|---|---|---|
| `CLAUDE.md` (этот файл) | Обзор модуля, стек, архитектура | При новом модуле, смене стека или структуры |
| `specs/2026-06-22-governor-ai-assistant.md` | Полная спецификация v1 | При изменении функциональных требований |
| `plans/2026-06-21-kamchatka-ai-phase2.md` | План реализации фазы 2 | При добавлении/удалении задач |
| `.env.example` | Все переменные окружения | При добавлении новой env-переменной |
| `deploy/RUNBOOK.md` | Эксплуатация VPS | При изменении деплоя (пока не создан) |

---

## Commands

```bash
# Локальный запуск
cd kamchatka-ai
pip install -r requirements.txt
cp .env.example .env         # заполнить ключи
python main.py

# Тесты
pytest tests/ -v

# Деплой на VPS
python deploy_to_vps.py

# VPS: управление
ssh user@vps "systemctl restart kamchatka-ai"
ssh user@vps "journalctl -u kamchatka-ai -f"
```

---

## Самообновление

**Правило:** в начале каждой сессии прочитать этот файл. В конце — обновить если изменилась архитектура.

| Что изменилось | Обновить |
|---|---|
| Новый модуль / файл | `CLAUDE.md` → Структура + Архитектура |
| Новая команда бота | `CLAUDE.md` → Архитектура; `specs/` при смене требований |
| Новая env-переменная | `.env.example` + `CLAUDE.md` → Tech Stack |
| Новая таблица SQLite | `CLAUDE.md` → Архитектура (db/models.py) |
| Написан тест | `CLAUDE.md` → раздел Тестирование |
| Изменился деплой | `deploy/RUNBOOK.md` + `CLAUDE.md` → Commands |
| Изменились требования | `specs/2026-06-22-governor-ai-assistant.md` |
