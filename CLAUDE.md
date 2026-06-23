# neuro-agent — контекст для агента

Монорепозиторий ИИ-проектов для органов власти Камчатского края.
Три автономных модуля: протоколирование совещаний Губернатора, персональный Telegram-дайджест, агент дайджеста для Минспорта.
Все данные остаются в закрытом контуре — облачные LLM API не используются.

---

## Структура проекта

```
neuro-agent/
├── gov-protocol/          # ИИ-протоколирование совещаний (MVP, дедлайн 30.06.2026)
│   ├── app/               # FastAPI: routers/, services/, workers/, models/, templates/
│   ├── static/css/        # kamchatka.css — дизайн-система
│   ├── scripts/           # create_admin.py, make_manual.py
│   ├── deploy/            # setup_vps.sh, govprotocol.service (systemd)
│   ├── tests/             # ПУСТО — критический долг
│   ├── alembic/           # миграции не созданы (используется init_db)
│   ├── deploy_to_vps.py   # rsync + ssh
│   ├── docker-compose.yml # backend + postgres + redis + celery
│   └── CLAUDE.md          # детальный контекст модуля ↓ читать там
│
├── governor-bot/          # Telegram-дайджест для Губернатора (24/7 на VPS)
│   ├── bot.py             # точка входа, расписание, команды
│   ├── collectors/        # rss.py, telegram_ch.py, max_ch.py, weather.py, youtube.py
│   ├── digest_builder.py  # сборка дайджеста
│   ├── analyzer.py        # ИИ-анализ тональности (Claude API)
│   ├── storage.py         # SQLite avacha.db
│   ├── deploy_to_vps.py   # деплой на VPS Aeza
│   └── config.yaml.example
│
├── minsport/              # Агент дайджеста ЕСЭД + Госпочта для Минспорта
│   ├── main_agent.py      # оркестратор
│   ├── esed.py / gospochta.py  # Playwright-краулеры
│   ├── extractor.py       # PDF/OCR/DOCX → текст
│   ├── summarizer.py      # Ollama qwen2.5 (локально)
│   ├── report_builder.py  # генерация PDF
│   ├── esed_router.py     # маршрутизатор входящих документов
│   └── CLAUDE.md          # детальный контекст модуля ↓ читать там
│
└── docs/
    └── projects/          # 01-gov-protocol.md, 02-avacha-bot.md, 03-minsport.md, 04-kgau-cuso.md
```

---

## Tech Stack

| Модуль | Слой | Технология |
|--------|------|-----------|
| gov-protocol | Web / SSR | FastAPI 0.115 + Jinja2 + Alpine.js + htmx |
| gov-protocol | БД | SQLAlchemy 2.0 + PostgreSQL (прод) / SQLite (dev) |
| gov-protocol | Очередь | Celery 5.4 + Redis 5.1 |
| gov-protocol | Транскрипция | faster-whisper large-v2 (CPU); TEST_MODE=true → mock |
| gov-protocol | LLM | Ollama qwen2.5:7b (on-premise, localhost:11434) |
| gov-protocol | Поиск | ChromaDB 0.5 + sentence-transformers paraphrase-multilingual |
| gov-protocol | Экспорт | python-docx + WeasyPrint (ГОСТ-шаблон) |
| gov-protocol | Аутентификация | JWT (cookie), 8 ч, 3 роли |
| governor-bot | Коллекторы | Telethon (TG MTProto) + RSS + MAX-API + YouTube Data API |
| governor-bot | LLM | Claude claude-sonnet-4-6 (Anthropic API) |
| governor-bot | Хранилище | SQLite avacha.db |
| governor-bot | Деплой | VPS Aeza, systemd unit `avacha` |
| minsport | Краулинг | Playwright (Python), headless Chrome |
| minsport | Извлечение | pdfplumber + pytesseract (OCR) + python-docx |
| minsport | LLM | Ollama qwen2.5 (локально, без интернета) |
| minsport | Отчёт | reportlab PDF → сетевой диск |
| minsport | Планировщик | Windows Task Scheduler, 17:00 ежедневно |

---

## Архитектура

```
                ┌─────────────────────────────────────────────────┐
                │              ПОЛЬЗОВАТЕЛИ                        │
                │  Губернатор  │  Госслужащие   │  Министр спорта │
                └──────┬───────┴───────┬─────────┴────────┬────────┘
                       │               │                   │
              Telegram Bot      Браузер (Web)        Сетевой диск
                       │               │                   │
              ┌────────▼───┐  ┌────────▼───────┐  ┌───────▼──────┐
              │governor-bot│  │  gov-protocol  │  │   minsport   │
              │  bot.py    │  │  FastAPI SSR   │  │ main_agent.py│
              └─────┬──────┘  └────────┬───────┘  └───────┬──────┘
                    │                  │                   │
          ┌─────────▼───────┐  ┌───────▼──────┐  ┌───────▼──────┐
          │  Collectors:    │  │  Celery       │  │  Playwright  │
          │  RSS/TG/MAX/YT  │  │  Worker       │  │  ЕСЭД/Почта  │
          └─────────┬───────┘  └───────┬──────┘  └───────┬──────┘
                    │                  │                   │
          ┌─────────▼───────┐  ┌───────▼──────┐  ┌───────▼──────┐
          │  Claude API     │  │  Ollama      │  │  Ollama      │
          │  (Anthropic)    │  │  qwen2.5:7b  │  │  qwen2.5     │
          └─────────────────┘  └──────────────┘  └──────────────┘
```

---

## 5 ключевых решений

| # | Решение | Почему |
|---|---------|--------|
| 1 | **Ollama on-premise** в gov-protocol и minsport | Данные Губернатора и Минспорта не покидают контур; 152-ФЗ |
| 2 | **TEST_MODE=true** в gov-protocol | faster-whisper large-v2 на CPU = 3-4× реального времени; dev/demo без GPU — мгновенно |
| 3 | **Claude API** только в governor-bot | Дайджест не содержит секретных данных; Claude лучше локальных LLM для аналитики на русском |
| 4 | **Playwright** в minsport вместо API | ЕСЭД Дело и Госпочта не предоставляют API; единственный доступный интерфейс — браузер |
| 5 | **SSR (Jinja2)** в gov-protocol | Аудитория — госслужащие 40+; минимум JS, нет CORS/CSRF-проблем в закрытом контуре |

---

## Тестирование

| Модуль | Состояние | Как запустить |
|--------|-----------|---------------|
| gov-protocol | ❌ `tests/` пустая (критический долг) | `pytest gov-protocol/tests/ -v` |
| governor-bot | ✅ `smoke_test.py`, `tests/` | `cd governor-bot && python smoke_test.py` |
| minsport | ⚠️ базовые импорты | `cd minsport && python test_imports.py` |

**Ручной чек-лист перед деплоем gov-protocol:**
- [ ] Войти как vasylkova@kamgov.ru / Staff1234! → создать совещание → «Запустить тест»
- [ ] Протокол открывается: краткая выписка / поручения / стенограмма
- [ ] Скачать DOCX и PDF — файлы открываются корректно
- [ ] Поиск по ключевому слову находит результат в архиве
- [ ] Войти как admin@kamgov.ru → Журнал → видны входы с ФИО
- [ ] Войти как salkova@kamgov.ru (reader) → нет кнопки «Создать совещание»

---

## Документация

| Файл | Содержит | Когда обновлять |
|------|----------|-----------------|
| `CLAUDE.md` (этот файл) | Обзор монорепо, стек, архитектура | При добавлении нового модуля или смене стека |
| `gov-protocol/CLAUDE.md` | Детальный контекст gov-protocol | При изменении роутеров, моделей, деплоя |
| `minsport/CLAUDE.md` | Детальный контекст minsport | При изменении краулеров, форматов отчёта |
| `docs/projects/*.md` | Статус, чек-листы, команда каждого проекта | При смене приоритетов, дедлайнов, состава |
| `governor-bot/config.yaml.example` | Все env-переменные бота | При добавлении нового источника/ключа |
| `gov-protocol/.env.example` | Переменные окружения | При добавлении новой env-переменной |

---

## Commands

```bash
# === gov-protocol ===
cd gov-protocol
pip install -r requirements.txt
python scripts/create_admin.py              # один раз
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload   # dev
docker-compose up --build -d               # прод
python deploy_to_vps.py                    # деплой на VPS kamgov

# === governor-bot ===
cd governor-bot
pip install -r requirements.txt
cp config.yaml.example config.yaml         # заполнить ключи
python bot.py                              # запуск
python smoke_test.py                       # быстрая проверка
python deploy_to_vps.py                    # деплой на VPS Aeza
# VPS: systemctl restart avacha / journalctl -u avacha -f

# === minsport ===
cd minsport
pip install -r requirements.txt
python test_imports.py                     # проверка зависимостей
python main_agent.py                       # запуск агента вручную
# Windows: Task Scheduler → run_now.bat (17:00 ежедневно)
```

---

## Самообновление

**Правило**: в начале сессии прочитать этот файл + CLAUDE.md нужного модуля. В конце — если изменилась архитектура или стек, обновить файлы до коммита.

| Что изменилось | Обновить |
|----------------|----------|
| Новый модуль / сервис | `CLAUDE.md` корень → Структура + Архитектура + Tech Stack |
| Новый роутер в gov-protocol | `gov-protocol/CLAUDE.md` → схема + Commands |
| Новый коллектор в governor-bot | `governor-bot/config.yaml.example` + `CLAUDE.md` корень |
| Новый краулер в minsport | `minsport/CLAUDE.md` → Архитектура |
| Новая env-переменная | соответствующий `.env.example` или `config.yaml.example` |
| Изменился дедлайн / статус проекта | `docs/projects/<N>-*.md` |
| Написан тест | CLAUDE.md модуля → раздел Тестирование |
