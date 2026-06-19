# АВАЧА — контекст для агента

Telegram-бот «АВАЧА» — персональный ИИ-дайджест для Губернатора Камчатского края.
Читает Telegram-каналы (Telethon), RSS-ленты и YouTube, анализирует тональность через Claude API,
и каждое утро отправляет структурированный дайджест с репутационным алертом при резком росте негатива.
Работает 24/7 на VPS Aeza под systemd-юнитом `avacha`.

---

## Структура проекта

```
governor-bot/
├── bot.py                 # точка входа: команды, планировщик, оркестрация
├── analyzer.py            # Claude API: тональность, ai_summary, репутация
├── digest_builder.py      # сборка финального текста дайджеста
├── analytics.py           # недельная статистика, alert-логика
├── error_handler.py       # классификация ошибок Claude API: LLMError, classify_anthropic_error
├── storage.py             # SQLite avacha.db: каналы, дайджесты, настройки
├── config.py              # загрузка config.yaml
├── config.yaml            # ключи и настройки (не в git)
├── config.yaml.example    # шаблон конфига
├── collectors/
│   ├── rss.py             # feedparser: региональные + федеральные RSS
│   ├── telegram_ch.py     # Telethon: чтение каналов по username
│   ├── max_ch.py          # MAX: опрос сообщений через Bot API
│   ├── max_receiver.py    # MAX: приём входящих (polling в потоке)
│   ├── max_common.py      # нормализация имён MAX-каналов
│   ├── weather.py         # OpenWeatherMap: погода Петропавловска
│   └── youtube.py         # YouTube Data API v3: видео по запросам
├── tests/                 # pytest: unit + интеграционные
├── deploy/
│   ├── avacha.service     # systemd unit
│   ├── setup_vps.sh       # первичная настройка VPS
│   └── RUNBOOK.md         # эксплуатационная документация
├── deploy_to_vps.py       # rsync + ssh restart
├── smoke_test.py          # быстрая проверка без Telegram
└── research.md            # конкурентный анализ и решения
```

---

## Tech Stack

| Слой | Технология | Назначение |
|---|---|---|
| Бот | python-telegram-bot 21.11 + job-queue | Команды, расписание дайджеста |
| LLM | Claude claude-sonnet-4-6 (Anthropic API) | Тональность, ai_summary, дайджест |
| Каналы TG | Telethon 1.39 (User API) | Чтение каналов, не Bot API |
| Каналы MAX | requests + MAX Bot API | Опрос и приём сообщений ВКонтакте |
| RSS | feedparser 6.0 | Региональные и федеральные СМИ |
| YouTube | google-api-python-client 2.140 | Видео по ключевым запросам |
| Погода | OpenWeatherMap API | Прогноз для Петропавловска |
| БД | SQLite (avacha.db) | Каналы, дайджесты, настройки |
| Деплой | rsync + ssh + systemd | VPS Aeza, автозапуск |

---

## Архитектура

```
Губернатор (Telegram)
        │
        ▼
   bot.py (handlers + APScheduler)
        │
   ┌────┴──────────────┐
   │   Collectors      │
   │  rss / tg / max   │──→ avacha.db (storage.py)
   │  youtube / weather│
   └────┬──────────────┘
        │  ~40 items (региональные приоритет)
        ▼
   analyzer.py
   └─→ Claude API (тональность + ai_summary)
        │
        ▼
   digest_builder.py
   └─→ финальный текст дайджеста
        │
        ▼
   bot.py → send_message → Губернатор
```

Приоритизация контента: `regional + telegram + max` (до 22) → `federal` (до 13) → `youtube` (до 5).

---

## Обработка ошибок LLM

Ключевой принцип: **пользователь никогда не видит технический traceback**. Все ошибки Claude API классифицируются в `error_handler.py`:

| Файл | Роль |
|------|------|
| `error_handler.py` | `classify_anthropic_error()` → `LLMError(user_message, dev_message)` |
| `analyzer.py` | При ошибке батча → `logging.error(dev_message)` + fallback с `sentiment="нейтрально"` |
| `bot.py` | `user_friendly_digest_error(e)` → русское сообщение пользователю |

Принцип деградации: если Claude недоступен, бот **всё равно отправляет дайджест** — просто без тональности и AI-саммари. Падение LLM не останавливает работу бота.

---

## 5 ключевых решений

| # | Решение | Почему |
|---|---|---|
| 1 | **Telethon вместо Bot API для TG-каналов** | Bot API не читает чужие каналы; Telethon — User API с сессией реального аккаунта |
| 2 | **MAX-приёмник в отдельном потоке** | Polling MAX не должен блокировать event loop Telegram-бота; `threading.Thread(daemon=True)` |
| 3 | **Кириллические команды через MessageHandler + regex** | Telegram не поддерживает кириллицу как `/команды`; ловим текстом через `filters.Regex` |
| 4 | **Длинные ответы режутся на чанки по 3500 символов** | Лимит Telegram API — 4096; `_split_chunks` режет по границам строк, не рвёт ссылки |
| 5 | **Репутационный алерт по дельте, не по абсолюту** | Важен резкий спад, а не стабильно низкий уровень; `analytics.should_alert(today, yesterday)` |

---

## Тестирование

```
tests/
├── test_storage.py          # CRUD каналов, дайджестов, настроек
├── test_storage_p1.py       # сохранённые материалы
├── test_storage_max.py      # MAX-каналы в storage
├── test_analyzer.py         # тональность (mock Claude)
├── test_digest_builder.py   # сборка дайджеста
├── test_analytics.py        # недельная статистика, alert-порог
├── test_rss.py              # RSS-парсер
├── test_weather.py          # погода (mock HTTP)
├── test_youtube.py          # YouTube (mock API)
├── test_channel_commands.py # /добавить_канал, /удалить_канал
├── test_max_collector.py    # MAX-коллектор
├── test_max_receiver.py     # MAX-приёмник
├── test_max_matching.py     # нормализация имён MAX-каналов
└── test_digest_integration.py  # интеграционный: полный пайплайн
```

**Запуск:** `cd governor-bot && pytest tests/ -v`  
**Быстрая проверка без Telegram:** `python smoke_test.py`

**Чек-лист перед деплоем:**
- [ ] `pytest tests/ -v` — все зелёные
- [ ] `python smoke_test.py` — дайджест генерируется без ошибок
- [ ] `config.yaml` заполнен (bot_token, api_id, api_hash, claude api_key)
- [ ] Telethon-сессия активна (`.session`-файл присутствует)

---

## Документация

| Файл | Содержит | Когда обновлять |
|---|---|---|
| `CLAUDE.md` | Обзор архитектуры и контекст агента | При добавлении коллектора, команды или смене стека |
| `config.yaml.example` | Все конфигурационные ключи | При добавлении нового API-ключа или параметра |
| `deploy/RUNBOOK.md` | Эксплуатация, перезапуск, логи VPS | При изменении деплоя или команд systemd |
| `research.md` | Конкурентный анализ, решения по архитектуре | При добавлении нового источника или изменении концепции |

---

## Commands

```bash
# Локальный запуск
pip install -r requirements.txt
cp config.yaml.example config.yaml   # заполнить ключи
python bot.py

# Быстрая проверка (без Telegram)
python smoke_test.py

# Тесты
pytest tests/ -v

# Деплой на VPS
python deploy_to_vps.py

# VPS: управление
ssh user@vps "systemctl restart avacha"
ssh user@vps "journalctl -u avacha -f"
```

---

## Самообновление

**Правило:** в начале сессии прочитать этот файл. В конце — если что-то изменилось, обновить до коммита.

| Что изменилось | Обновить |
|---|---|
| Новый коллектор | `CLAUDE.md` → Структура + Архитектура + Tech Stack |
| Новая команда бота | `CLAUDE.md` → Архитектура; `deploy/RUNBOOK.md` при необходимости |
| Новый API-ключ | `config.yaml.example` + `CLAUDE.md` → Tech Stack |
| Изменился деплой / systemd | `deploy/RUNBOOK.md` + `deploy/setup_vps.sh` |
| Написан тест | `CLAUDE.md` → раздел Тестирование |
| Изменилась концепция источников | `research.md` |
