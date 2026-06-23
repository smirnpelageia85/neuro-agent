# gov-protocol — контекст для агента

ИИ-система автоматического протоколирования совещаний Губернатора и Правительства Камчатского края.
Принимает аудио → транскрибирует (faster-whisper) → генерирует структурированный протокол с поручениями (Ollama) → экспортирует DOCX/PDF.
Руководитель: Зубарь Михаил Михайлович. Дедлайн MVP: 30 июня 2026. Деплой: VPS kamgov.

---

## Структура проекта

```
gov-protocol/
├── app/
│   ├── main.py               # точка входа FastAPI, подключение роутеров
│   ├── config.py             # настройки через pydantic-settings (.env)
│   ├── database.py           # SQLAlchemy engine, init_db(), get_db()
│   ├── models/               # ORM: user, meeting, transcript, protocol, audit
│   ├── routers/              # HTTP-маршруты: auth, meetings, recording,
│   │   │                     #   protocols, search, export, admin
│   ├── services/             # бизнес-логика: transcription, analysis,
│   │   │                     #   search_service, export_service
│   ├── workers/              # Celery-задачи: transcription_task, analysis_task
│   └── templates/            # Jinja2 HTML (dashboard, protocol_view, ...)
├── static/css/               # kamchatka.css — дизайн-система
├── scripts/
│   ├── create_admin.py       # первичное создание пользователей
│   └── make_manual.py        # генерация PDF-инструкции для сотрудников
├── deploy/
│   ├── setup_vps.sh          # скрипт первичной настройки VPS
│   └── govprotocol.service   # systemd unit
├── tests/                    # пусто — тесты не написаны
├── alembic/                  # миграции не созданы; БД через init_db()
├── deploy_to_vps.py          # скрипт деплоя (rsync + ssh)
├── docker-compose.yml        # продакшен: backend + postgres + redis + celery
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Tech Stack

| Слой | Технология | Версия | Назначение |
|---|---|---|---|
| Web framework | FastAPI | 0.115 | HTTP API + Jinja2 SSR |
| Server | Uvicorn | 0.30 | ASGI-сервер |
| ORM / DB | SQLAlchemy + PostgreSQL | 2.0 / 15+ | продакшен; SQLite — только локальный dev |
| Миграции | Alembic | 1.13 | не активированы, TODO |
| Очередь задач | Celery + Redis | 5.4 / 5.1 | асинхронная транскрипция и анализ |
| Транскрипция | faster-whisper | 1.0 | large-v2, CPU; `TEST_MODE=true` → mock |
| LLM / анализ | Ollama (qwen2.5:7b) | — | локальный, данные не покидают контур |
| Векторный поиск | ChromaDB | 0.5 | семантический поиск по транскриптам |
| Embeddings | sentence-transformers | 3.1 | модель paraphrase-multilingual |
| Экспорт | python-docx + WeasyPrint | 1.1 / 62 | DOCX и PDF по ГОСТ-шаблону |
| Аутентификация | JWT (python-jose) | — | cookie `access_token`, 8 ч |
| Frontend | Alpine.js + htmx | — | реактивность без SPA |
| Тесты | pytest + pytest-asyncio | 8.3 | директория `tests/` пуста |

---

## Архитектура

```
Браузер (Alpine.js + htmx)
    │  HTTP / form-submit / SSE
    ▼
FastAPI (app/main.py)
    ├── /auth          → routers/auth.py       → models/user.py
    ├── /meetings      → routers/meetings.py   → models/meeting.py
    ├── /record        → routers/recording.py  → workers/transcription_task.py
    │                                              │
    │                                         Celery Worker
    │                                              ├── faster-whisper (CPU)
    │                                              └── Ollama API (localhost:11434)
    ├── /protocols     → routers/protocols.py  → models/protocol.py
    ├── /search        → routers/search.py     → services/search_service.py
    │                                              └── ChromaDB
    ├── /export        → routers/export.py     → services/export_service.py
    │                                              └── DOCX / PDF
    └── /admin         → routers/admin.py      → models/audit.py

Хранилище:
    PostgreSQL (prod) / SQLite (dev)  ←→  SQLAlchemy
    ChromaDB (векторы транскриптов)
    ./audio_data/                     (аудиофайлы, не в git)
```

---

## 5 ключевых решений

| # | Решение | Почему |
|---|---|---|
| 1 | **TEST_MODE=true** — mock-транскрипция и mock-анализ | faster-whisper large-v2 на CPU — 3-4x от реального времени; dev/demo без GPU работает мгновенно |
| 2 | **SSR (Jinja2) вместо SPA** | Целевая аудитория — госслужащие 40+, минимум JS-зависимостей, нет проблем с CORS/CSRF в закрытом контуре |
| 3 | **Ollama on-premise** | Данные совещаний Губернатора не покидают периметр; 152-ФЗ; никаких облачных LLM API |
| 4 | **Celery + Redis для транскрипции** | Транскрипция часа аудио занимает 20+ мин; нельзя держать HTTP-соединение; задача уходит в очередь, UI polling |
| 5 | **Три роли (admin / staff / reader)** | admin — полный доступ + журнал аудита; staff — создание и редактирование; reader — только просмотр (для министров и советников) |

---

## Тестирование

**Тесты не написаны** — `tests/` пустая директория. Это критический долг.

### Ручной чек-лист демо (проверять перед каждым деплоем)

```
[ ] Войти как vasylkova@kamgov.ru / Staff1234!
[ ] Создать совещание → "Запустить тест" → стенограмма появилась за 2-3 сек
[ ] "Открыть протокол" → вкладки: Краткая выписка / Поручения / Стенограмма
[ ] Скачать DOCX — файл открывается, реквизиты заполнены
[ ] Скачать PDF — файл открывается корректно
[ ] Поиск: ввести "капитальный" → найдёт по архиву
[ ] Войти как admin@kamgov.ru → Журнал → видны все входы с ФИО
[ ] Войти как salkova@kamgov.ru (reader) → нет кнопки "Создать совещание"
```

### Где писать тесты

- `tests/test_auth.py` — login, JWT, роли
- `tests/test_meetings.py` — CRUD совещаний
- `tests/test_transcription.py` — mock pipeline
- `tests/test_export.py` — DOCX/PDF структура

Запуск: `pytest tests/ -v`

---

## Документация

| Файл | Содержит | Когда обновлять |
|---|---|---|
| `CLAUDE.md` | Контекст для агента: архитектура, стек, решения | При изменении архитектуры, добавлении модуля, смене стека |
| `README.md` | Быстрый старт, команда проекта, сценарий демо | При изменении команды, портов, процедуры запуска |
| `research.md` | Конкурентный анализ, best practices | При добавлении нового конкурента или фичи из анализа |
| `.env.example` | Переменные окружения с пояснениями | При добавлении новой env-переменной |
| `deploy/setup_vps.sh` | Скрипт первичной настройки сервера | При изменении инфраструктуры или зависимостей OS |
| `scripts/create_admin.py` | Создание пользователей по умолчанию | При изменении списка пользователей или ролей |

---

## Commands

```bash
# --- Локальный запуск (тестовый режим, без Docker) ---
pip install -r requirements.txt
python scripts/create_admin.py          # один раз
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# → http://localhost:8000

# --- Продакшен (Docker) ---
cp .env.example .env                    # заполнить реальные пароли
docker-compose up --build -d
docker-compose exec backend python scripts/create_admin.py

# --- Деплой на VPS ---
python deploy_to_vps.py                 # rsync + ssh restart

# --- Тесты ---
pytest tests/ -v

# --- Celery worker (нужен при TEST_MODE=false) ---
celery -A app.workers.celery_app worker --loglevel=info
```

### Пользователи по умолчанию

| Email | Пароль | Роль |
|---|---|---|
| admin@kamgov.ru | Admin1234! | Администратор |
| vasylkova@kamgov.ru | Staff1234! | Сотрудник протокола |
| sudejkina@kamgov.ru | Staff1234! | Сотрудник протокола |
| salkova@kamgov.ru | Reader1234! | Читатель |

**Сменить пароли при первом входе в продакшен.**

---

## Самообновление: какой файл за что отвечает

При изменении кода агент (Claude) обязан обновить соответствующие файлы:

| Что изменилось | Обновить |
|---|---|
| Новый роутер / эндпоинт | `CLAUDE.md` → схема архитектуры + раздел Commands |
| Новая env-переменная | `.env.example` + `CLAUDE.md` → раздел Tech Stack или Config |
| Новая зависимость | `requirements.txt` + `CLAUDE.md` → таблица Tech Stack |
| Изменился порядок деплоя | `README.md` + `deploy/setup_vps.sh` + `CLAUDE.md` → Commands |
| Новая роль пользователя | `scripts/create_admin.py` + `CLAUDE.md` → таблица ролей |
| Написан тест | `CLAUDE.md` → раздел Тестирование, чек-лист |
| Изменилась модель данных | `app/models/*.py` + `CLAUDE.md` → схема архитектуры |
| Подключён новый сервис (векторный, граф и др.) | `CLAUDE.md` → Структура + Архитектура + Tech Stack |

**Правило**: в начале каждой сессии прочитать этот файл. В конце сессии — если архитектура изменилась, обновить `CLAUDE.md` первым действием перед коммитом.

---

## TODO (критический долг)

`static/js/recording.js` отсутствует · `alembic/versions/` пуст (init_db вместо миграций) · `tests/` пуст · SQLite в прод недопустим · faster-whisper на VPS не тестировался · `app/middleware/` пуст
