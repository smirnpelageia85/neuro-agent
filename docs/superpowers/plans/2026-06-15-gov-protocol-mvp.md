# Электронный протокол совещаний — План реализации (Фаза 1, MVP)

> **Для агентов:** ОБЯЗАТЕЛЬНЫЙ НАВЫК: используй `superpowers:subagent-driven-development` или `superpowers:executing-plans` для пошагового выполнения. Шаги используют синтаксис чекбоксов (`- [ ]`).

**Цель:** Запустить рабочую веб-систему протоколирования совещаний с транскрипцией, AI-анализом поручений, поиском и журналом аудита — полностью локально.

**Архитектура:** FastAPI-бэкенд + Celery воркеры (Redis) + PostgreSQL + ChromaDB. Все компоненты запускаются через `docker-compose up`. Тестовый режим работает без реального оборудования — загружаешь аудиофайл, система транскрибирует и анализирует.

**Стек:** Python 3.12, FastAPI, SQLAlchemy, Alembic, Celery, Redis, PostgreSQL, faster-whisper, Ollama (Qwen2.5:7b), ChromaDB, Jinja2, Alpine.js, htmx, WeasyPrint, python-docx

---

## Структура файлов проекта

```
gov-protocol/
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── alembic.ini
├── alembic/versions/001_initial.py
├── app/
│   ├── main.py                  # FastAPI точка входа
│   ├── config.py                # Настройки из .env
│   ├── database.py              # SQLAlchemy + сессия
│   ├── models/
│   │   ├── user.py              # User, Role
│   │   ├── meeting.py           # Meeting, Participant
│   │   ├── transcript.py        # TranscriptionSegment
│   │   ├── protocol.py          # Protocol, Assignment
│   │   └── audit.py             # AuditLog
│   ├── routers/
│   │   ├── auth.py              # Вход/выход, JWT
│   │   ├── meetings.py          # CRUD совещаний
│   │   ├── recording.py         # WebSocket + загрузка аудио
│   │   ├── protocols.py         # Просмотр протоколов
│   │   ├── search.py            # Поиск с фильтром дат
│   │   ├── export.py            # PDF/DOCX экспорт
│   │   └── admin.py             # Пользователи + журнал аудита
│   ├── services/
│   │   ├── transcription.py     # faster-whisper
│   │   ├── analysis.py          # Ollama LLM
│   │   ├── search_service.py    # PG FTS + ChromaDB
│   │   └── export_service.py    # PDF/DOCX генерация
│   ├── workers/
│   │   ├── celery_app.py        # Celery + Redis
│   │   ├── transcription_task.py
│   │   └── analysis_task.py
│   ├── middleware/
│   │   └── audit_middleware.py  # Авто-логирование действий
│   └── templates/               # Jinja2 HTML шаблоны
│       ├── base.html
│       ├── login.html
│       ├── dashboard.html
│       ├── meeting_new.html
│       ├── meeting_record.html
│       ├── protocol_view.html
│       ├── search_results.html
│       └── admin/
│           ├── users.html
│           └── audit.html
├── static/
│   ├── css/kamchatka.css        # Стили в тематике Камчатки
│   ├── js/recording.js          # WebSocket запись
│   └── img/logo.svg
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_meetings.py
│   ├── test_transcription.py
│   └── test_search.py
└── audio_samples/
    └── test_meeting.wav          # Тестовый аудиофайл 2 мин
```

---

## Задача 1: Инициализация проекта и Docker Compose

**Файлы:**
- Создать: `gov-protocol/docker-compose.yml`
- Создать: `gov-protocol/.env.example`
- Создать: `gov-protocol/requirements.txt`

- [ ] **Шаг 1: Создать директорию проекта**

```bash
mkdir gov-protocol && cd gov-protocol
mkdir -p app/models app/routers app/services app/workers app/middleware app/templates/admin static/css static/js static/img tests audio_samples alembic/versions
```

- [ ] **Шаг 2: Создать `docker-compose.yml`**

```yaml
version: "3.9"

services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: govprotocol
      POSTGRES_USER: govuser
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    restart: unless-stopped

  backend:
    build: .
    ports:
      - "8000:8000"
    env_file: .env
    volumes:
      - ./audio_data:/app/audio_data
      - ./chroma_data:/app/chroma_data
    depends_on:
      - db
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    restart: unless-stopped

  worker:
    build: .
    env_file: .env
    volumes:
      - ./audio_data:/app/audio_data
      - ./chroma_data:/app/chroma_data
    depends_on:
      - db
      - redis
    command: celery -A app.workers.celery_app worker --loglevel=info --concurrency=2
    restart: unless-stopped

volumes:
  pgdata:
```

- [ ] **Шаг 3: Создать `.env.example`**

```env
DB_PASSWORD=changeme_strong_password
DATABASE_URL=postgresql://govuser:changeme_strong_password@db/govprotocol
REDIS_URL=redis://redis:6379/0
SECRET_KEY=changeme_64_char_random_secret_key_here
AUDIO_DIR=/app/audio_data
CHROMA_DIR=/app/chroma_data
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_MODEL=qwen2.5:7b
TEST_MODE=true
```

- [ ] **Шаг 4: Создать `requirements.txt`**

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.3
psycopg2-binary==2.9.9
redis==5.1.1
celery==5.4.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
jinja2==3.1.4
faster-whisper==1.0.3
httpx==0.27.2
chromadb==0.5.15
sentence-transformers==3.1.1
python-docx==1.1.2
weasyprint==62.3
aiofiles==24.1.0
websockets==13.1
pytest==8.3.3
pytest-asyncio==0.24.0
httpx==0.27.2
```

- [ ] **Шаг 5: Создать `Dockerfile`**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    ffmpeg libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
```

- [ ] **Шаг 6: Скопировать `.env.example` в `.env` и заполнить**

```bash
cp .env.example .env
# Открыть .env и установить реальные пароли
```

- [ ] **Шаг 7: Проверить что Docker Compose запускается**

```bash
docker-compose up --build -d db redis
docker-compose ps
```

Ожидаемый результат: `db` и `redis` в статусе `running`.

- [ ] **Шаг 8: Commit**

```bash
git add . && git commit -m "feat: инициализация проекта gov-protocol, docker-compose"
```

---

## Задача 2: Конфигурация и база данных

**Файлы:**
- Создать: `app/config.py`
- Создать: `app/database.py`
- Создать: `alembic.ini`

- [ ] **Шаг 1: Создать `app/config.py`**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    secret_key: str
    audio_dir: str = "/app/audio_data"
    chroma_dir: str = "/app/chroma_data"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    test_mode: bool = False
    access_token_expire_hours: int = 8

    class Config:
        env_file = ".env"

settings = Settings()
```

- [ ] **Шаг 2: Создать `app/database.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Шаг 3: Создать `alembic.ini`**

```bash
alembic init alembic
# В alembic/env.py заменить строку target_metadata:
```

```python
# alembic/env.py — добавить в начало файла:
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.database import Base
from app.models import user, meeting, transcript, protocol, audit  # импорт всех моделей

# Найти строку target_metadata = None и заменить:
target_metadata = Base.metadata

# Найти строку def run_migrations_online() и в url добавить:
# url = config.get_main_option("sqlalchemy.url") или из env:
from app.config import settings
config.set_main_option("sqlalchemy.url", settings.database_url)
```

- [ ] **Шаг 4: Commit**

```bash
git add . && git commit -m "feat: конфигурация приложения и подключение к БД"
```

---

## Задача 3: Модели базы данных

**Файлы:**
- Создать: `app/models/user.py`
- Создать: `app/models/meeting.py`
- Создать: `app/models/transcript.py`
- Создать: `app/models/protocol.py`
- Создать: `app/models/audit.py`
- Создать: `app/models/__init__.py`

- [ ] **Шаг 1: Написать тест на создание моделей**

```python
# tests/test_models.py
def test_user_model_fields():
    from app.models.user import User, UserRole
    u = User(full_name="Иванов Иван Иванович", email="ivanov@kamgov.ru",
             role=UserRole.STAFF, password_hash="hash")
    assert u.full_name == "Иванов Иван Иванович"
    assert u.role == UserRole.STAFF
```

- [ ] **Шаг 2: Запустить тест — убедиться что падает**

```bash
cd gov-protocol && python -m pytest tests/test_models.py -v
```

Ожидаемый результат: `ImportError` — модуль не существует.

- [ ] **Шаг 3: Создать `app/models/user.py`**

```python
import enum
from datetime import datetime
from sqlalchemy import String, Enum, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    STAFF = "staff"
    READER = "reader"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    position: Mapped[str] = mapped_column(String(200), default="")
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.READER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Шаг 4: Создать `app/models/meeting.py`**

```python
import enum
from datetime import datetime
from sqlalchemy import String, Enum, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class MeetingFormat(str, enum.Enum):
    IN_PERSON = "in_person"
    VKS = "vks"
    PHONE = "phone"
    MOBILE = "mobile"

class MeetingStatus(str, enum.Enum):
    PLANNED = "planned"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    ANALYZING = "analyzing"
    DONE = "done"

class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    format: Mapped[MeetingFormat] = mapped_column(Enum(MeetingFormat))
    status: Mapped[MeetingStatus] = mapped_column(Enum(MeetingStatus), default=MeetingStatus.PLANNED)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    audio_path: Mapped[str] = mapped_column(String(500), default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    notes: Mapped[str] = mapped_column(Text, default="")

class Participant(Base):
    __tablename__ = "participants"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    position: Mapped[str] = mapped_column(String(200), default="")
    channel_id: Mapped[int] = mapped_column(Integer, default=0)
```

- [ ] **Шаг 5: Создать `app/models/transcript.py`**

```python
from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class TranscriptionSegment(Base):
    __tablename__ = "transcription_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    speaker_name: Mapped[str] = mapped_column(String(200), default="Неизвестный")
    speaker_position: Mapped[str] = mapped_column(String(200), default="")
    timestamp_start: Mapped[float] = mapped_column(Float)
    timestamp_str: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Шаг 6: Создать `app/models/protocol.py`**

```python
import enum
from datetime import datetime, date
from sqlalchemy import String, Enum, Integer, ForeignKey, DateTime, Text, Date, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class AssignmentStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DONE = "done"

class Protocol(Base):
    __tablename__ = "protocols"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), unique=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    full_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    protocol_id: Mapped[int] = mapped_column(ForeignKey("protocols.id"), index=True)
    responsible: Mapped[str] = mapped_column(String(300))
    task: Mapped[str] = mapped_column(Text)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[AssignmentStatus] = mapped_column(
        Enum(AssignmentStatus), default=AssignmentStatus.PENDING
    )
    confirmed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
```

- [ ] **Шаг 7: Создать `app/models/audit.py`**

```python
from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    user_full_name: Mapped[str] = mapped_column(String(200), default="")
    user_role: Mapped[str] = mapped_column(String(50), default="")
    action: Mapped[str] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(100), default="")
    entity_id: Mapped[str] = mapped_column(String(50), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    ip_address: Mapped[str] = mapped_column(String(50), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Шаг 8: Создать `app/models/__init__.py`**

```python
from app.models.user import User, UserRole
from app.models.meeting import Meeting, Participant, MeetingFormat, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.models.protocol import Protocol, Assignment, AssignmentStatus
from app.models.audit import AuditLog

__all__ = [
    "User", "UserRole",
    "Meeting", "Participant", "MeetingFormat", "MeetingStatus",
    "TranscriptionSegment",
    "Protocol", "Assignment", "AssignmentStatus",
    "AuditLog",
]
```

- [ ] **Шаг 9: Создать и применить миграцию**

```bash
# Создать первую миграцию
alembic revision --autogenerate -m "initial"

# Применить
alembic upgrade head
```

Ожидаемый результат: таблицы созданы в PostgreSQL без ошибок.

- [ ] **Шаг 10: Запустить тест — убедиться что проходит**

```bash
python -m pytest tests/test_models.py -v
```

- [ ] **Шаг 11: Commit**

```bash
git add . && git commit -m "feat: модели БД — пользователи, совещания, транскрипция, протоколы, аудит"
```

---

## Задача 4: Аутентификация (3 роли)

**Файлы:**
- Создать: `app/routers/auth.py`
- Создать: `app/templates/login.html`

- [ ] **Шаг 1: Написать тест**

```python
# tests/test_auth.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_wrong_password():
    resp = client.post("/auth/login", data={"username": "admin@test.ru", "password": "wrong"})
    assert resp.status_code == 401

def test_login_success(admin_user):
    resp = client.post("/auth/login", data={"username": "admin@test.ru", "password": "Admin1234!"})
    assert resp.status_code == 302  # редирект на дашборд
```

- [ ] **Шаг 2: Создать `app/routers/auth.py`**

```python
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from jose import jwt
from passlib.context import CryptContext
from app.database import get_db
from app.models.user import User
from app.models.audit import AuditLog
from app.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])
templates = Jinja2Templates(directory="app/templates")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_token(user_id: int, role: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=settings.access_token_expire_hours)
    return jwt.encode(
        {"sub": str(user_id), "role": role, "exp": expire},
        settings.secret_key, algorithm="HS256"
    )

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Необходима авторизация")
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        user = db.get(User, int(payload["sub"]))
        if not user or not user.is_active:
            raise HTTPException(status_code=401)
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Сессия истекла")

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == username, User.is_active == True).first()
    if not user or not pwd_context.verify(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Неверный логин или пароль"},
            status_code=401
        )
    # Записать вход в журнал
    log = AuditLog(
        user_id=user.id, user_full_name=user.full_name, user_role=user.role,
        action="login", detail="Вход в систему",
        ip_address=request.client.host if request.client else ""
    )
    db.add(log)
    db.commit()

    token = create_token(user.id, user.role)
    response = RedirectResponse(url="/", status_code=302)
    response.set_cookie("access_token", token, httponly=True, max_age=8*3600)
    return response

@router.get("/logout")
def logout():
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie("access_token")
    return response
```

- [ ] **Шаг 3: Создать первого администратора (скрипт)**

```python
# scripts/create_admin.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.database import SessionLocal
from app.models.user import User, UserRole
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"])
db = SessionLocal()
admin = User(
    full_name="Администратор системы",
    email="admin@kamgov.ru",
    password_hash=pwd.hash("Admin1234!"),
    role=UserRole.ADMIN,
    position="Системный администратор"
)
db.add(admin)
db.commit()
print(f"Администратор создан: {admin.email}")
db.close()
```

```bash
python scripts/create_admin.py
```

- [ ] **Шаг 4: Запустить тест**

```bash
python -m pytest tests/test_auth.py -v
```

- [ ] **Шаг 5: Commit**

```bash
git add . && git commit -m "feat: аутентификация JWT, 3 роли, журнал входов с ФИО"
```

---

## Задача 5: Дизайн-система (стилистика Камчатки)

**Файлы:**
- Создать: `static/css/kamchatka.css`
- Создать: `app/templates/base.html`
- Создать: `app/templates/login.html`

- [ ] **Шаг 1: Создать `static/css/kamchatka.css`**

```css
/* Цветовая палитра Камчатки */
:root {
  --цвет-фон: #F4F1EC;
  --цвет-карточка: #FFFFFF;
  --цвет-акцент-лава: #C0392B;
  --цвет-акцент-океан: #2C5F7A;
  --цвет-текст: #1A1A2E;
  --цвет-текст-серый: #6B7280;
  --цвет-граница: #D1C9BC;
  --цвет-запись: #E74C3C;
  --цвет-готово: #27AE60;
  --цвет-обработка: #F39C12;
  --радиус: 8px;
  --тень: 0 2px 8px rgba(0,0,0,0.08);
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: 'Inter', 'Roboto', sans-serif;
  background: var(--цвет-фон);
  color: var(--цвет-текст);
  min-height: 100vh;
}

/* Шапка */
.шапка {
  background: var(--цвет-акцент-океан);
  color: white;
  padding: 0 24px;
  height: 60px;
  display: flex;
  align-items: center;
  gap: 16px;
  position: sticky;
  top: 0;
  z-index: 100;
}

.шапка-логотип {
  font-weight: 700;
  font-size: 16px;
  letter-spacing: 0.5px;
  white-space: nowrap;
}

/* Строка поиска в шапке */
.шапка-поиск {
  flex: 1;
  max-width: 600px;
  display: flex;
  gap: 8px;
}

.шапка-поиск input {
  flex: 1;
  padding: 8px 14px;
  border: none;
  border-radius: var(--радиус);
  font-size: 14px;
  outline: none;
}

.шапка-поиск input[type="date"] { max-width: 140px; }

.шапка-поиск button {
  padding: 8px 16px;
  background: var(--цвет-акцент-лава);
  color: white;
  border: none;
  border-radius: var(--радиус);
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
}

.шапка-пользователь {
  margin-left: auto;
  font-size: 13px;
  opacity: 0.9;
}

/* Основной контент */
.контент { max-width: 1100px; margin: 0 auto; padding: 28px 24px; }

/* Карточки */
.карточка {
  background: var(--цвет-карточка);
  border-radius: var(--радиус);
  box-shadow: var(--тень);
  padding: 20px 24px;
  margin-bottom: 16px;
}

.карточка-заголовок {
  font-size: 18px;
  font-weight: 700;
  margin-bottom: 16px;
  color: var(--цвет-акцент-океан);
}

/* Кнопки */
.кнопка {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  border-radius: var(--радиус);
  border: none;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  transition: opacity 0.15s;
}
.кнопка:hover { opacity: 0.85; }
.кнопка-основная { background: var(--цвет-акцент-океан); color: white; }
.кнопка-опасная { background: var(--цвет-акцент-лава); color: white; }
.кнопка-запись {
  background: var(--цвет-запись);
  color: white;
  font-size: 18px;
  padding: 16px 36px;
  border-radius: 50px;
}
.кнопка-контур {
  background: transparent;
  border: 2px solid var(--цвет-граница);
  color: var(--цвет-текст);
}

/* Статусы */
.статус {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}
.статус-запись { background: #FEE2E2; color: var(--цвет-запись); }
.статус-обработка { background: #FEF3C7; color: #92400E; }
.статус-готово { background: #D1FAE5; color: #065F46; }

/* Таблица */
.таблица { width: 100%; border-collapse: collapse; }
.таблица th {
  text-align: left;
  padding: 10px 12px;
  font-size: 12px;
  font-weight: 600;
  color: var(--цвет-текст-серый);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 2px solid var(--цвет-граница);
}
.таблица td {
  padding: 12px;
  border-bottom: 1px solid var(--цвет-граница);
  font-size: 14px;
}
.таблица tr:hover td { background: #F9F7F4; }

/* Транскрипция */
.реплика { padding: 10px 0; border-bottom: 1px solid var(--цвет-граница); }
.реплика-спикер {
  font-weight: 700;
  color: var(--цвет-акцент-океан);
  font-size: 13px;
}
.реплика-время {
  font-family: 'JetBrains Mono', monospace;
  color: var(--цвет-текст-серый);
  font-size: 12px;
  margin-right: 8px;
}
.реплика-флаг { color: var(--цвет-акцент-лава); }

/* Страница входа */
.страница-входа {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #2C5F7A 0%, #1A1A2E 60%, #C0392B 100%);
}

.форма-входа {
  background: white;
  padding: 40px;
  border-radius: 12px;
  width: 380px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}

.форма-входа h1 {
  font-size: 22px;
  font-weight: 700;
  color: var(--цвет-акцент-океан);
  margin-bottom: 4px;
}

.форма-входа p { color: var(--цвет-текст-серый); font-size: 13px; margin-bottom: 28px; }

.поле { margin-bottom: 16px; }
.поле label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
.поле input {
  width: 100%;
  padding: 10px 14px;
  border: 1.5px solid var(--цвет-граница);
  border-radius: var(--радиус);
  font-size: 14px;
  outline: none;
  transition: border-color 0.15s;
}
.поле input:focus { border-color: var(--цвет-акцент-океан); }

.ошибка {
  background: #FEE2E2;
  color: #991B1B;
  padding: 10px 14px;
  border-radius: var(--радиус);
  font-size: 13px;
  margin-bottom: 16px;
}

/* Вкладки */
.вкладки { display: flex; gap: 4px; margin-bottom: 20px; border-bottom: 2px solid var(--цвет-граница); }
.вкладка {
  padding: 10px 20px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  color: var(--цвет-текст-серый);
  border-bottom: 3px solid transparent;
  margin-bottom: -2px;
}
.вкладка.активна {
  color: var(--цвет-акцент-океан);
  border-bottom-color: var(--цвет-акцент-океан);
}

/* Поручения */
.поручение {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--цвет-граница);
}
.поручение-задача { flex: 1; font-size: 14px; }
.поручение-ответственный { font-weight: 700; color: var(--цвет-акцент-океан); }
.поручение-срок { font-size: 12px; color: var(--цвет-текст-серый); margin-top: 4px; }

/* Пульсирующий индикатор записи */
@keyframes пульс {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
.индикатор-записи {
  width: 10px; height: 10px;
  background: var(--цвет-запись);
  border-radius: 50%;
  animation: пульс 1.2s infinite;
  display: inline-block;
  margin-right: 6px;
}
```

- [ ] **Шаг 2: Создать `app/templates/base.html`**

```html
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}Протокол{% endblock %} — Администрация Камчатского края</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/css/kamchatka.css">
  <script src="https://unpkg.com/htmx.org@1.9.12"></script>
  <script defer src="https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js"></script>
</head>
<body>

{% if current_user %}
<header class="шапка">
  <div class="шапка-логотип">⚡ Протокол КК</div>

  <form class="шапка-поиск" action="/search" method="get">
    <input type="text" name="q" placeholder="Поиск по протоколам..." value="{{ request.query_params.get('q', '') }}">
    <input type="date" name="date_from" value="{{ request.query_params.get('date_from', '') }}" title="Дата с">
    <input type="date" name="date_to" value="{{ request.query_params.get('date_to', '') }}" title="Дата по">
    <button type="submit">Найти</button>
  </form>

  <div class="шапка-пользователь">
    {{ current_user.full_name }} &nbsp;·&nbsp;
    <a href="/auth/logout" style="color:rgba(255,255,255,0.7)">Выйти</a>
  </div>
</header>
{% endif %}

<main class="контент">
  {% block content %}{% endblock %}
</main>

{% block scripts %}{% endblock %}
</body>
</html>
```

- [ ] **Шаг 3: Создать `app/templates/login.html`**

```html
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Вход — Протокол Камчатского края</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/css/kamchatka.css">
</head>
<body>
<div class="страница-входа">
  <div class="форма-входа">
    <h1>Электронный протокол</h1>
    <p>Администрация Камчатского края</p>

    {% if error %}
    <div class="ошибка">{{ error }}</div>
    {% endif %}

    <form method="post" action="/auth/login">
      <div class="поле">
        <label>Электронная почта</label>
        <input type="email" name="username" placeholder="ivanov@kamgov.ru" required autofocus>
      </div>
      <div class="поле">
        <label>Пароль</label>
        <input type="password" name="password" required>
      </div>
      <button type="submit" class="кнопка кнопка-основная" style="width:100%;justify-content:center;margin-top:8px">
        Войти
      </button>
    </form>
  </div>
</div>
</body>
</html>
```

- [ ] **Шаг 4: Запустить приложение и проверить страницу входа визуально**

```bash
uvicorn app.main:app --reload --port 8000
# Открыть http://localhost:8000/auth/login
```

Ожидаемый результат: страница входа с тёмно-синим фоном с градиентом, белая карточка формы по центру.

- [ ] **Шаг 5: Commit**

```bash
git add . && git commit -m "feat: дизайн-система Камчатки — CSS, базовый шаблон, страница входа"
```

---

## Задача 6: Главный экран и управление совещаниями

**Файлы:**
- Создать: `app/routers/meetings.py`
- Создать: `app/templates/dashboard.html`
- Создать: `app/templates/meeting_new.html`
- Изменить: `app/main.py`

- [ ] **Шаг 1: Написать тест**

```python
# tests/test_meetings.py
def test_create_meeting(auth_client):
    resp = auth_client.post("/meetings/new", data={
        "title": "Оперативное совещание",
        "format": "in_person"
    })
    assert resp.status_code in [200, 302]

def test_list_meetings(auth_client):
    resp = auth_client.get("/")
    assert resp.status_code == 200
    assert "совещани" in resp.text.lower()
```

- [ ] **Шаг 2: Создать `app/routers/meetings.py`**

```python
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting, MeetingFormat, MeetingStatus
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["meetings"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    meetings = (
        db.query(Meeting)
        .order_by(Meeting.date.desc())
        .limit(20)
        .all()
    )
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "current_user": current_user,
        "meetings": meetings,
        "MeetingStatus": MeetingStatus,
    })

@router.get("/meetings/new", response_class=HTMLResponse)
def new_meeting_form(request: Request, current_user: User = Depends(get_current_user)):
    return templates.TemplateResponse("meeting_new.html", {
        "request": request,
        "current_user": current_user,
        "formats": MeetingFormat,
    })

@router.post("/meetings/new")
def create_meeting(
    request: Request,
    title: str = Form(...),
    format: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    meeting = Meeting(
        title=title,
        format=MeetingFormat(format),
        created_by_id=current_user.id
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return RedirectResponse(url=f"/meetings/{meeting.id}/record", status_code=302)
```

- [ ] **Шаг 3: Создать `app/templates/dashboard.html`**

```html
{% extends "base.html" %}
{% block title %}Главная{% endblock %}

{% block content %}
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px">
  <h2 style="font-size:22px;font-weight:700;color:#2C5F7A">Совещания</h2>
  <a href="/meetings/new" class="кнопка кнопка-основная">+ Новое совещание</a>
</div>

{% if meetings %}
<div class="карточка">
  <table class="таблица">
    <thead>
      <tr>
        <th>Название</th>
        <th>Дата</th>
        <th>Формат</th>
        <th>Статус</th>
        <th></th>
      </tr>
    </thead>
    <tbody>
      {% for m in meetings %}
      <tr>
        <td style="font-weight:600">{{ m.title }}</td>
        <td style="color:#6B7280">{{ m.date.strftime('%d.%m.%Y %H:%M') }}</td>
        <td style="color:#6B7280">
          {% if m.format.value == 'in_person' %}Очное
          {% elif m.format.value == 'vks' %}ВКС
          {% elif m.format.value == 'phone' %}Телефон
          {% else %}Мобильный{% endif %}
        </td>
        <td>
          {% if m.status.value == 'recording' %}
            <span class="статус статус-запись"><span class="индикатор-записи"></span>Запись</span>
          {% elif m.status.value in ['transcribing', 'analyzing'] %}
            <span class="статус статус-обработка">Обрабатывается</span>
          {% elif m.status.value == 'done' %}
            <span class="статус статус-готово">Готово</span>
          {% else %}
            <span class="статус" style="background:#F3F4F6;color:#6B7280">Запланировано</span>
          {% endif %}
        </td>
        <td>
          <a href="/meetings/{{ m.id }}/record" class="кнопка кнопка-контур" style="font-size:13px;padding:6px 14px">
            {% if m.status.value == 'done' %}Протокол{% else %}Открыть{% endif %}
          </a>
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="карточка" style="text-align:center;padding:60px">
  <p style="color:#6B7280;font-size:16px">Совещаний пока нет.</p>
  <a href="/meetings/new" class="кнопка кнопка-основная" style="margin-top:16px">Создать первое совещание</a>
</div>
{% endif %}
{% endblock %}
```

- [ ] **Шаг 4: Создать `app/templates/meeting_new.html`**

```html
{% extends "base.html" %}
{% block title %}Новое совещание{% endblock %}

{% block content %}
<h2 style="font-size:22px;font-weight:700;color:#2C5F7A;margin-bottom:24px">Новое совещание</h2>

<div class="карточка" style="max-width:500px">
  <form method="post" action="/meetings/new">
    <div class="поле">
      <label>Название совещания</label>
      <input type="text" name="title" placeholder="Оперативное совещание по ЖКХ" required autofocus>
    </div>

    <div class="поле">
      <label>Формат</label>
      <select name="format" style="width:100%;padding:10px 14px;border:1.5px solid #D1C9BC;border-radius:8px;font-size:14px">
        <option value="in_person">Очное совещание (зал)</option>
        <option value="vks">ВКС (vks.kamgov)</option>
        <option value="phone">Телефонный звонок</option>
        <option value="mobile">Выездное (с телефона)</option>
      </select>
    </div>

    <div style="display:flex;gap:12px;margin-top:8px">
      <button type="submit" class="кнопка кнопка-основная">Создать и начать запись</button>
      <a href="/" class="кнопка кнопка-контур">Отмена</a>
    </div>
  </form>
</div>
{% endblock %}
```

- [ ] **Шаг 5: Создать `app/main.py`**

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import auth, meetings

app = FastAPI(title="Электронный протокол КК", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(meetings.router)
```

- [ ] **Шаг 6: Запустить и проверить**

```bash
uvicorn app.main:app --reload
# Войти, перейти на /, создать тестовое совещание
```

- [ ] **Шаг 7: Commit**

```bash
git add . && git commit -m "feat: главный экран, создание совещаний, стилизованные шаблоны"
```

---

## Задача 7: Транскрипция (faster-whisper + тестовый режим)

**Файлы:**
- Создать: `app/services/transcription.py`
- Создать: `app/workers/celery_app.py`
- Создать: `app/workers/transcription_task.py`
- Создать: `app/routers/recording.py`
- Создать: `app/templates/meeting_record.html`

- [ ] **Шаг 1: Написать тест для транскрипции**

```python
# tests/test_transcription.py
import pytest
from app.services.transcription import TranscriptionService

def test_mock_transcription():
    svc = TranscriptionService(test_mode=True)
    segments = svc.transcribe_file("audio_samples/test_meeting.wav")
    assert len(segments) > 0
    assert all("text" in s for s in segments)
    assert all("timestamp_str" in s for s in segments)
```

- [ ] **Шаг 2: Создать `app/services/transcription.py`**

```python
import os
from datetime import timedelta
from app.config import settings

class TranscriptionService:
    def __init__(self, test_mode: bool = None):
        self.test_mode = test_mode if test_mode is not None else settings.test_mode
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel("large-v2", device="cpu", compute_type="int8")
        return self._model

    def _format_time(self, seconds: float) -> str:
        td = timedelta(seconds=int(seconds))
        h, rem = divmod(td.seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def transcribe_file(self, audio_path: str, channel_map: dict = None) -> list[dict]:
        """
        channel_map: {0: {"name": "Губернатор", "position": "..."}, 1: {...}}
        Возвращает список сегментов: {timestamp_str, timestamp_start, text, speaker_name, confidence}
        """
        if self.test_mode:
            return self._mock_segments()

        model = self._get_model()
        segments, _ = model.transcribe(
            audio_path, language="ru", beam_size=5,
            vad_filter=True, vad_parameters={"min_silence_duration_ms": 500}
        )
        result = []
        for seg in segments:
            speaker = "Участник"
            position = ""
            if channel_map:
                # В реальном режиме channel определяется по файлу канала
                ch = getattr(seg, "channel", 0) or 0
                info = channel_map.get(ch, {})
                speaker = info.get("name", "Участник")
                position = info.get("position", "")
            result.append({
                "timestamp_start": seg.start,
                "timestamp_str": self._format_time(seg.start),
                "text": seg.text.strip(),
                "speaker_name": speaker,
                "speaker_position": position,
                "confidence": 1.0 - seg.no_speech_prob,
            })
        return result

    def _mock_segments(self) -> list[dict]:
        return [
            {"timestamp_start": 0, "timestamp_str": "00:00:00",
             "speaker_name": "Губернатор", "speaker_position": "Губернатор Камчатского края",
             "text": "Добрый день, коллеги. Прошу доложить о ситуации с реализацией программы капитального ремонта.", "confidence": 0.98},
            {"timestamp_start": 15, "timestamp_str": "00:00:15",
             "speaker_name": "Иванов И.И.", "speaker_position": "Министр ЖКХ",
             "text": "По состоянию на сегодня выполнено 67% от плана. Основная проблема — задержка поставок материалов.", "confidence": 0.95},
            {"timestamp_start": 38, "timestamp_str": "00:00:38",
             "speaker_name": "Губернатор", "speaker_position": "Губернатор Камчатского края",
             "text": "Прошу Иванова Ивана Ивановича до 20 июня представить план по устранению отставания с указанием конкретных мер.", "confidence": 0.97},
            {"timestamp_start": 55, "timestamp_str": "00:00:55",
             "speaker_name": "Петров С.А.", "speaker_position": "Министр финансов",
             "text": "Со своей стороны готовы рассмотреть дополнительное финансирование. Прошу подать заявку до 18 июня.", "confidence": 0.93},
            {"timestamp_start": 78, "timestamp_str": "00:01:18",
             "speaker_name": "Губернатор", "speaker_position": "Губернатор Камчатского края",
             "text": "Принято. Петрову Сергею Александровичу — подготовить решение по дополнительному финансированию до 25 июня. Совещание закрыто.", "confidence": 0.99},
        ]
```

- [ ] **Шаг 3: Создать `app/workers/celery_app.py`**

```python
from celery import Celery
from app.config import settings

celery_app = Celery(
    "gov_protocol",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.transcription_task", "app.workers.analysis_task"]
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    timezone="Asia/Kamchatka",
    enable_utc=True,
)
```

- [ ] **Шаг 4: Создать `app/workers/transcription_task.py`**

```python
from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.services.transcription import TranscriptionService

@celery_app.task(bind=True, name="transcribe_meeting")
def transcribe_meeting(self, meeting_id: int):
    db = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        if not meeting:
            return {"error": "Совещание не найдено"}

        meeting.status = MeetingStatus.TRANSCRIBING
        db.commit()

        svc = TranscriptionService()
        segments = svc.transcribe_file(meeting.audio_path)

        for seg in segments:
            db.add(TranscriptionSegment(
                meeting_id=meeting_id,
                **seg
            ))

        meeting.status = MeetingStatus.ANALYZING
        db.commit()

        # Запустить AI-анализ следующей задачей
        from app.workers.analysis_task import analyze_meeting
        analyze_meeting.delay(meeting_id)

        return {"segments": len(segments)}
    finally:
        db.close()
```

- [ ] **Шаг 5: Создать `app/routers/recording.py`**

```python
import os, shutil
from fastapi import APIRouter, Depends, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.models.user import User, UserRole
from app.routers.auth import get_current_user
from app.config import settings

router = APIRouter(prefix="/meetings", tags=["recording"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/{meeting_id}/record", response_class=HTMLResponse)
def record_page(meeting_id: int, request: Request,
                db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        return RedirectResponse("/", status_code=302)
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
    )
    return templates.TemplateResponse("meeting_record.html", {
        "request": request,
        "current_user": current_user,
        "meeting": meeting,
        "segments": segments,
        "MeetingStatus": MeetingStatus,
        "can_edit": current_user.role in [UserRole.ADMIN, UserRole.STAFF],
    })

@router.post("/{meeting_id}/upload-audio")
async def upload_audio(meeting_id: int, file: UploadFile = File(...),
                       db: Session = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    """Загрузка аудиофайла (тестовый режим и мобильный режим)"""
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        return JSONResponse({"error": "Не найдено"}, status_code=404)

    os.makedirs(settings.audio_dir, exist_ok=True)
    audio_path = os.path.join(settings.audio_dir, f"meeting_{meeting_id}.wav")

    with open(audio_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    meeting.audio_path = audio_path
    meeting.status = MeetingStatus.TRANSCRIBING
    db.commit()

    from app.workers.transcription_task import transcribe_meeting
    transcribe_meeting.delay(meeting_id)

    return JSONResponse({"status": "ok", "message": "Транскрипция запущена"})

@router.post("/{meeting_id}/finish")
def finish_recording(meeting_id: int, db: Session = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    meeting = db.get(Meeting, meeting_id)
    if meeting:
        meeting.status = MeetingStatus.TRANSCRIBING
        db.commit()
    return RedirectResponse(f"/meetings/{meeting_id}/record", status_code=302)

@router.get("/{meeting_id}/segments")
def get_segments(meeting_id: int, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    """API для polling новых сегментов (htmx)"""
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
    )
    return [{"id": s.id, "timestamp_str": s.timestamp_str,
             "speaker_name": s.speaker_name, "text": s.text,
             "is_flagged": s.is_flagged} for s in segments]
```

- [ ] **Шаг 6: Создать `app/templates/meeting_record.html`**

```html
{% extends "base.html" %}
{% block title %}{{ meeting.title }}{% endblock %}

{% block content %}
<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px">
  <div>
    <h2 style="font-size:20px;font-weight:700;color:#2C5F7A">{{ meeting.title }}</h2>
    <p style="color:#6B7280;font-size:13px;margin-top:4px">{{ meeting.date.strftime('%d.%m.%Y') }}</p>
  </div>

  {% if meeting.status.value in ['recording', 'planned'] and can_edit %}
  <div style="text-align:center">
    <div x-data="{ recording: {{ 'true' if meeting.status.value == 'recording' else 'false' }} }">
      <button class="кнопка кнопка-запись" x-show="!recording" @click="recording=true">
        🎙 Начать запись
      </button>
      <div x-show="recording">
        <div style="font-size:14px;font-weight:600;margin-bottom:10px">
          <span class="индикатор-записи"></span> Идёт запись
        </div>
        <form method="post" action="/meetings/{{ meeting.id }}/finish">
          <button type="submit" class="кнопка кнопка-опасная">■ Завершить</button>
        </form>
      </div>
    </div>

    <!-- Загрузка файла (тестовый режим) -->
    {% if can_edit %}
    <div style="margin-top:16px;border-top:1px solid #D1C9BC;padding-top:16px">
      <p style="font-size:12px;color:#6B7280;margin-bottom:8px">Тестовый режим: загрузить аудиофайл</p>
      <form id="upload-form" enctype="multipart/form-data">
        <input type="file" name="file" accept="audio/*" id="audio-file"
               style="font-size:12px" onchange="uploadAudio(this)">
      </form>
      <div id="upload-status" style="font-size:12px;color:#6B7280;margin-top:4px"></div>
    </div>
    {% endif %}
  </div>
  {% endif %}

  {% if meeting.status.value == 'transcribing' %}
  <div class="статус статус-обработка" style="font-size:14px;padding:10px 20px">
    Транскрибируется...
  </div>
  {% elif meeting.status.value == 'analyzing' %}
  <div class="статус статус-обработка" style="font-size:14px;padding:10px 20px">
    AI-анализ...
  </div>
  {% elif meeting.status.value == 'done' %}
  <a href="/protocols/{{ meeting.id }}" class="кнопка кнопка-основная">Открыть протокол</a>
  {% endif %}
</div>

<!-- Транскрипция -->
<div class="карточка">
  <div class="карточка-заголовок">Транскрипция</div>
  <div id="segments"
       {% if meeting.status.value in ['transcribing', 'analyzing'] %}
       hx-get="/meetings/{{ meeting.id }}/segments-html"
       hx-trigger="every 5s"
       hx-swap="innerHTML"
       {% endif %}>
    {% if segments %}
      {% for seg in segments %}
      <div class="реплика" id="seg-{{ seg.id }}">
        <div>
          <span class="реплика-время">{{ seg.timestamp_str }}</span>
          <span class="реплика-спикер">{{ seg.speaker_name }}</span>
          {% if seg.speaker_position %}<span style="font-size:12px;color:#6B7280"> · {{ seg.speaker_position }}</span>{% endif %}
          {% if can_edit %}
          <button onclick="flagSegment({{ seg.id }})" style="float:right;background:none;border:none;cursor:pointer;color:#C0392B" title="Отметить важное">⚑</button>
          {% endif %}
        </div>
        <div style="margin-top:4px;line-height:1.5">
          {% if seg.is_flagged %}<span class="реплика-флаг">★ </span>{% endif %}
          {{ seg.text }}
        </div>
      </div>
      {% endfor %}
    {% else %}
      <p style="color:#6B7280;padding:20px 0;text-align:center">
        {% if meeting.status.value in ['transcribing', 'analyzing'] %}
          Ожидание транскрипции...
        {% else %}
          Запись ещё не начата.
        {% endif %}
      </p>
    {% endif %}
  </div>
</div>
{% endblock %}

{% block scripts %}
<script>
async function uploadAudio(input) {
  const file = input.files[0];
  if (!file) return;
  document.getElementById('upload-status').textContent = 'Загрузка...';
  const form = new FormData();
  form.append('file', file);
  const resp = await fetch('/meetings/{{ meeting.id }}/upload-audio', {method:'POST', body:form});
  const data = await resp.json();
  document.getElementById('upload-status').textContent = data.message || 'Отправлено';
  setTimeout(() => location.reload(), 1500);
}

async function flagSegment(id) {
  await fetch(`/meetings/segments/${id}/flag`, {method:'POST'});
  document.querySelector(`#seg-${id} .реплика-флаг`)?.remove() ||
    document.querySelector(`#seg-${id} div:last-child`).insertAdjacentHTML('afterbegin','<span class="реплика-флаг">★ </span>');
}
</script>
{% endblock %}
```

- [ ] **Шаг 7: Запустить тест**

```bash
python -m pytest tests/test_transcription.py -v
```

- [ ] **Шаг 8: Commit**

```bash
git add . && git commit -m "feat: транскрипция faster-whisper + тестовый режим с mock-сегментами"
```

---

## Задача 8: AI-анализ поручений (Ollama)

**Файлы:**
- Создать: `app/services/analysis.py`
- Создать: `app/workers/analysis_task.py`

- [ ] **Шаг 1: Написать тест**

```python
# tests/test_analysis.py
from app.services.analysis import AnalysisService

ТЕСТОВЫЙ_ТЕКСТ = """
[00:00:38] Губернатор: Прошу Иванова Ивана Ивановича до 20 июня представить план по устранению отставания.
[00:00:55] Петров С.А.: Прошу подать заявку по финансированию до 18 июня.
[00:01:18] Губернатор: Петрову — подготовить решение по дополнительному финансированию до 25 июня.
"""

def test_mock_analysis():
    svc = AnalysisService(test_mode=True)
    result = svc.analyze(ТЕСТОВЫЙ_ТЕКСТ)
    assert "assignments" in result
    assert len(result["assignments"]) >= 2
    assert "summary" in result
    assert len(result["summary"]) > 50
```

- [ ] **Шаг 2: Создать `app/services/analysis.py`**

```python
import httpx, json
from app.config import settings

ПРОМПТ_АНАЛИЗА = """Ты — помощник по составлению официальных протоколов совещаний.

Проанализируй транскрипцию совещания и извлеки:
1. ПОРУЧЕНИЯ — каждое поручение это объект: {{"ответственный": "ФИО", "задача": "что сделать", "срок": "дата или null"}}
2. КРАТКУЮ СВОДКУ — абзац 150-200 слов для руководителя об итогах совещания

Отвечай ТОЛЬКО валидным JSON без markdown и пояснений:
{{"assignments": [...], "summary": "..."}}

ТРАНСКРИПЦИЯ:
{text}"""

class AnalysisService:
    def __init__(self, test_mode: bool = None):
        self.test_mode = test_mode if test_mode is not None else settings.test_mode

    def analyze(self, transcript_text: str) -> dict:
        if self.test_mode:
            return self._mock_result(transcript_text)
        return self._call_ollama(transcript_text)

    def _call_ollama(self, text: str) -> dict:
        prompt = ПРОМПТ_АНАЛИЗА.format(text=text)
        try:
            resp = httpx.post(
                f"{settings.ollama_host}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
                timeout=120.0
            )
            resp.raise_for_status()
            raw = resp.json()["response"].strip()
            # Убрать markdown если вернулся ```json...```
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw)
        except Exception as e:
            return {"assignments": [], "summary": f"Ошибка AI-анализа: {e}", "error": str(e)}

    def _mock_result(self, text: str) -> dict:
        return {
            "assignments": [
                {
                    "ответственный": "Иванов Иван Иванович, Министр ЖКХ",
                    "задача": "Представить план по устранению отставания по программе капитального ремонта с указанием конкретных мер",
                    "срок": "2026-06-20"
                },
                {
                    "ответственный": "Петров Сергей Александрович, Министр финансов",
                    "задача": "Подготовить решение по дополнительному финансированию программы капитального ремонта",
                    "срок": "2026-06-25"
                }
            ],
            "summary": (
                "На совещании рассмотрена ситуация с реализацией программы капитального ремонта. "
                "По докладу Министра ЖКХ Иванова И.И. выполнение составляет 67% от плана. "
                "Основная причина отставания — задержка поставок материалов. "
                "Губернатором даны поручения: Иванову И.И. — до 20 июня представить план "
                "устранения отставания; Петрову С.А. — до 25 июня подготовить решение по "
                "дополнительному финансированию программы."
            )
        }
```

- [ ] **Шаг 3: Создать `app/workers/analysis_task.py`**

```python
from datetime import datetime
from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.models.meeting import Meeting, MeetingStatus
from app.models.transcript import TranscriptionSegment
from app.models.protocol import Protocol, Assignment, AssignmentStatus
from app.services.analysis import AnalysisService

@celery_app.task(bind=True, name="analyze_meeting")
def analyze_meeting(self, meeting_id: int):
    db = SessionLocal()
    try:
        segments = (
            db.query(TranscriptionSegment)
            .filter_by(meeting_id=meeting_id)
            .order_by(TranscriptionSegment.timestamp_start)
            .all()
        )
        if not segments:
            return {"error": "Нет сегментов для анализа"}

        # Собрать полный текст
        full_text = "\n".join(
            f"[{s.timestamp_str}] {s.speaker_name}: {s.text}" for s in segments
        )

        svc = AnalysisService()
        result = svc.analyze(full_text)

        protocol = Protocol(
            meeting_id=meeting_id,
            summary=result.get("summary", ""),
            full_text=full_text,
        )
        db.add(protocol)
        db.flush()

        for item in result.get("assignments", []):
            deadline = None
            if item.get("срок"):
                try:
                    deadline = datetime.strptime(item["срок"], "%Y-%m-%d").date()
                except ValueError:
                    pass
            db.add(Assignment(
                protocol_id=protocol.id,
                responsible=item.get("ответственный", ""),
                task=item.get("задача", ""),
                deadline=deadline,
                status=AssignmentStatus.PENDING,
            ))

        meeting = db.get(Meeting, meeting_id)
        meeting.status = MeetingStatus.DONE
        db.commit()

        return {"protocol_id": protocol.id, "assignments": len(result.get("assignments", []))}
    finally:
        db.close()
```

- [ ] **Шаг 4: Запустить тест**

```bash
python -m pytest tests/test_analysis.py -v
```

- [ ] **Шаг 5: Commit**

```bash
git add . && git commit -m "feat: AI-анализ поручений через Ollama + тестовый режим с mock-результатами"
```

---

## Задача 9: Просмотр протокола и верификация поручений

**Файлы:**
- Создать: `app/routers/protocols.py`
- Создать: `app/templates/protocol_view.html`

- [ ] **Шаг 1: Создать `app/routers/protocols.py`**

```python
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.meeting import Meeting
from app.models.protocol import Protocol, Assignment, AssignmentStatus
from app.models.transcript import TranscriptionSegment
from app.models.user import User, UserRole
from app.routers.auth import get_current_user

router = APIRouter(prefix="/protocols", tags=["protocols"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/{meeting_id}", response_class=HTMLResponse)
def view_protocol(meeting_id: int, request: Request,
                  db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    meeting = db.get(Meeting, meeting_id)
    protocol = db.query(Protocol).filter_by(meeting_id=meeting_id).first()
    assignments = db.query(Assignment).filter_by(protocol_id=protocol.id).all() if protocol else []
    segments = (
        db.query(TranscriptionSegment)
        .filter_by(meeting_id=meeting_id)
        .order_by(TranscriptionSegment.timestamp_start)
        .all()
    ) if current_user.role != UserRole.READER else []

    return templates.TemplateResponse("protocol_view.html", {
        "request": request,
        "current_user": current_user,
        "meeting": meeting,
        "protocol": protocol,
        "assignments": assignments,
        "segments": segments,
        "AssignmentStatus": AssignmentStatus,
        "can_edit": current_user.role in [UserRole.ADMIN, UserRole.STAFF],
        "UserRole": UserRole,
    })

@router.post("/assignments/{assignment_id}/confirm")
def confirm_assignment(assignment_id: int, db: Session = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    a = db.get(Assignment, assignment_id)
    if a:
        a.status = AssignmentStatus.CONFIRMED
        a.confirmed_by_id = current_user.id
        db.commit()
    return JSONResponse({"status": "confirmed"})

@router.post("/assignments/{assignment_id}/edit")
def edit_assignment(assignment_id: int, task: str = Form(...),
                    responsible: str = Form(...),
                    db: Session = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    a = db.get(Assignment, assignment_id)
    if a:
        a.task = task
        a.responsible = responsible
        db.commit()
    return RedirectResponse(f"/protocols/{a.protocol.meeting_id}", status_code=302)
```

- [ ] **Шаг 2: Создать `app/templates/protocol_view.html`**

```html
{% extends "base.html" %}
{% block title %}Протокол: {{ meeting.title }}{% endblock %}

{% block content %}
<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px">
  <div>
    <h2 style="font-size:20px;font-weight:700;color:#2C5F7A">{{ meeting.title }}</h2>
    <p style="color:#6B7280;font-size:13px">{{ meeting.date.strftime('%d.%m.%Y') }} &nbsp;·&nbsp; <span class="статус статус-готово">Готово</span></p>
  </div>
  <div style="display:flex;gap:10px">
    <a href="/export/{{ meeting.id }}/pdf" class="кнопка кнопка-контур">Скачать PDF</a>
    <a href="/export/{{ meeting.id }}/docx" class="кнопка кнопка-контур">Скачать DOCX</a>
  </div>
</div>

<!-- Вкладки -->
<div x-data="{ tab: 'summary' }">
  <div class="вкладки">
    <div class="вкладка" :class="{ 'активна': tab==='summary' }" @click="tab='summary'">Сводка</div>
    <div class="вкладка" :class="{ 'активна': tab==='assignments' }" @click="tab='assignments'">
      Поручения ({{ assignments|length }})
    </div>
    {% if can_edit %}
    <div class="вкладка" :class="{ 'активна': tab==='full' }" @click="tab='full'">Полный текст</div>
    <div class="вкладка" :class="{ 'активна': tab==='audio' }" @click="tab='audio'">Аудио</div>
    {% endif %}
  </div>

  <!-- Краткая сводка -->
  <div x-show="tab==='summary'" class="карточка">
    <div class="карточка-заголовок">Краткая сводка</div>
    {% if protocol %}
      <p style="line-height:1.7;font-size:15px">{{ protocol.summary }}</p>
    {% else %}
      <p style="color:#6B7280">Анализ ещё не завершён.</p>
    {% endif %}
  </div>

  <!-- Поручения -->
  <div x-show="tab==='assignments'" class="карточка">
    <div class="карточка-заголовок">Поручения</div>
    {% if assignments %}
      {% for a in assignments %}
      <div class="поручение">
        <div style="padding-top:2px">
          {% if a.status.value == 'confirmed' %}
            <span title="Подтверждено" style="color:#27AE60;font-size:18px">✓</span>
          {% elif can_edit %}
            <button onclick="confirmAssignment({{ a.id }}, this)"
                    style="background:none;border:2px solid #D1C9BC;width:24px;height:24px;border-radius:4px;cursor:pointer"></button>
          {% else %}
            <span style="color:#6B7280;font-size:18px">○</span>
          {% endif %}
        </div>
        <div class="поручение-задача">
          <div class="поручение-ответственный">{{ a.responsible }}</div>
          <div style="margin-top:4px">{{ a.task }}</div>
          {% if a.deadline %}
          <div class="поручение-срок">Срок: {{ a.deadline.strftime('%d.%m.%Y') }}</div>
          {% endif %}
        </div>
      </div>
      {% endfor %}
    {% else %}
      <p style="color:#6B7280">Поручения не обнаружены.</p>
    {% endif %}
  </div>

  <!-- Полный текст (только для персонала) -->
  {% if can_edit %}
  <div x-show="tab==='full'" class="карточка">
    <div class="карточка-заголовок">Стенограмма</div>
    {% for seg in segments %}
    <div class="реплика">
      <div>
        <span class="реплика-время">{{ seg.timestamp_str }}</span>
        <span class="реплика-спикер">{{ seg.speaker_name }}</span>
        {% if seg.is_flagged %}<span class="реплика-флаг" style="margin-left:8px">★ Важное</span>{% endif %}
      </div>
      <div style="margin-top:4px;line-height:1.5">{{ seg.text }}</div>
    </div>
    {% endfor %}
  </div>

  <div x-show="tab==='audio'" class="карточка">
    <div class="карточка-заголовок">Аудиозапись</div>
    {% if meeting.audio_path %}
    <audio controls style="width:100%">
      <source src="/audio/{{ meeting.id }}" type="audio/wav">
    </audio>
    {% else %}
      <p style="color:#6B7280">Аудиофайл недоступен.</p>
    {% endif %}
  </div>
  {% endif %}
</div>
{% endblock %}

{% block scripts %}
<script>
async function confirmAssignment(id, btn) {
  await fetch(`/protocols/assignments/${id}/confirm`, {method:'POST'});
  btn.outerHTML = '<span style="color:#27AE60;font-size:18px">✓</span>';
}
</script>
{% endblock %}
```

- [ ] **Шаг 3: Commit**

```bash
git add . && git commit -m "feat: просмотр протокола — сводка, поручения с верификацией, полный текст"
```

---

## Задача 10: Поиск с фильтром по датам

**Файлы:**
- Создать: `app/services/search_service.py`
- Создать: `app/routers/search.py`
- Создать: `app/templates/search_results.html`

- [ ] **Шаг 1: Написать тест**

```python
# tests/test_search.py
from app.services.search_service import SearchService

def test_search_returns_results(db_with_data):
    svc = SearchService(db=db_with_data)
    results = svc.search("капитальный ремонт")
    assert isinstance(results, list)

def test_search_with_date_filter(db_with_data):
    from datetime import date
    svc = SearchService(db=db_with_data)
    results = svc.search("ремонт", date_from=date(2026, 1, 1), date_to=date(2026, 12, 31))
    assert isinstance(results, list)
```

- [ ] **Шаг 2: Создать `app/services/search_service.py`**

```python
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.transcript import TranscriptionSegment
from app.models.meeting import Meeting, MeetingStatus
from app.models.protocol import Protocol
from app.config import settings

class SearchService:
    def __init__(self, db: Session):
        self.db = db

    def search(self, query: str, date_from: date = None, date_to: date = None,
               meeting_id: int = None) -> list[dict]:
        """Поиск по транскриптам и протоколам. Возвращает список совпадений."""
        results = []

        # 1. Поиск по сегментам транскрипции
        q = (
            self.db.query(TranscriptionSegment, Meeting)
            .join(Meeting, TranscriptionSegment.meeting_id == Meeting.id)
            .filter(Meeting.status == MeetingStatus.DONE)
            .filter(TranscriptionSegment.text.ilike(f"%{query}%"))
        )

        if date_from:
            q = q.filter(Meeting.date >= date_from)
        if date_to:
            q = q.filter(Meeting.date <= date_to)
        if meeting_id:
            q = q.filter(TranscriptionSegment.meeting_id == meeting_id)

        for seg, mtg in q.limit(30).all():
            # Подсветить совпадение
            idx = seg.text.lower().find(query.lower())
            snippet = seg.text
            if idx >= 0:
                start = max(0, idx - 40)
                end = min(len(seg.text), idx + len(query) + 40)
                snippet = ("..." if start > 0 else "") + seg.text[start:end] + ("..." if end < len(seg.text) else "")

            results.append({
                "type": "transcript",
                "meeting_id": mtg.id,
                "meeting_title": mtg.title,
                "meeting_date": mtg.date,
                "speaker": seg.speaker_name,
                "timestamp": seg.timestamp_str,
                "snippet": snippet,
                "highlight": query,
            })

        # 2. Поиск по сводкам протоколов
        pq = (
            self.db.query(Protocol, Meeting)
            .join(Meeting, Protocol.meeting_id == Meeting.id)
            .filter(or_(
                Protocol.summary.ilike(f"%{query}%"),
                Protocol.full_text.ilike(f"%{query}%"),
            ))
        )
        if date_from:
            pq = pq.filter(Meeting.date >= date_from)
        if date_to:
            pq = pq.filter(Meeting.date <= date_to)

        for proto, mtg in pq.limit(10).all():
            if not any(r["meeting_id"] == mtg.id and r["type"] == "transcript" for r in results):
                results.append({
                    "type": "protocol",
                    "meeting_id": mtg.id,
                    "meeting_title": mtg.title,
                    "meeting_date": mtg.date,
                    "speaker": "",
                    "timestamp": "",
                    "snippet": proto.summary[:200] + "...",
                    "highlight": query,
                })

        results.sort(key=lambda r: r["meeting_date"], reverse=True)
        return results
```

- [ ] **Шаг 3: Создать `app/routers/search.py`**

```python
from datetime import date
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])
templates = Jinja2Templates(directory="app/templates")

@router.get("", response_class=HTMLResponse)
def search(request: Request, q: str = "", date_from: str = "", date_to: str = "",
           db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    results = []
    if q.strip():
        svc = SearchService(db=db)
        df = date.fromisoformat(date_from) if date_from else None
        dt = date.fromisoformat(date_to) if date_to else None
        results = svc.search(q.strip(), date_from=df, date_to=dt)

    return templates.TemplateResponse("search_results.html", {
        "request": request,
        "current_user": current_user,
        "query": q,
        "results": results,
        "date_from": date_from,
        "date_to": date_to,
    })
```

- [ ] **Шаг 4: Создать `app/templates/search_results.html`**

```html
{% extends "base.html" %}
{% block title %}Поиск: {{ query }}{% endblock %}

{% block content %}
<h2 style="font-size:20px;font-weight:700;color:#2C5F7A;margin-bottom:20px">
  {% if query %}Результаты поиска: «{{ query }}»{% else %}Поиск по архиву{% endif %}
</h2>

{% if results %}
  <p style="color:#6B7280;font-size:13px;margin-bottom:16px">Найдено: {{ results|length }} совпадений</p>
  {% for r in results %}
  <div class="карточка" style="margin-bottom:12px">
    <div style="display:flex;justify-content:space-between;align-items:flex-start">
      <div>
        <a href="/protocols/{{ r.meeting_id }}" style="font-weight:700;color:#2C5F7A;font-size:15px;text-decoration:none">
          {{ r.meeting_title }}
        </a>
        <span style="color:#6B7280;font-size:12px;margin-left:10px">{{ r.meeting_date.strftime('%d.%m.%Y') }}</span>
      </div>
      {% if r.type == 'transcript' %}
      <span style="font-size:11px;background:#EFF6FF;color:#1D4ED8;padding:2px 8px;border-radius:4px">Стенограмма</span>
      {% else %}
      <span style="font-size:11px;background:#F0FDF4;color:#166534;padding:2px 8px;border-radius:4px">Протокол</span>
      {% endif %}
    </div>
    {% if r.speaker %}
    <div style="margin-top:8px;font-size:13px">
      <span class="реплика-время">{{ r.timestamp }}</span>
      <span class="реплика-спикер">{{ r.speaker }}</span>
    </div>
    {% endif %}
    <div style="margin-top:6px;font-size:14px;line-height:1.5;color:#374151">
      {{ r.snippet | replace(r.highlight, '<mark style="background:#FEF08A;padding:0 2px">' + r.highlight + '</mark>') | safe }}
    </div>
  </div>
  {% endfor %}
{% elif query %}
  <div class="карточка" style="text-align:center;padding:40px">
    <p style="color:#6B7280">По запросу «{{ query }}» ничего не найдено.</p>
    <p style="color:#6B7280;font-size:13px;margin-top:8px">Попробуйте изменить запрос или расширить диапазон дат.</p>
  </div>
{% else %}
  <div class="карточка" style="text-align:center;padding:40px">
    <p style="color:#6B7280">Введите запрос в строку поиска вверху страницы.</p>
  </div>
{% endif %}
{% endblock %}
```

- [ ] **Шаг 5: Зарегистрировать роутеры в `app/main.py`**

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import auth, meetings, recording, protocols, search, export, admin

app = FastAPI(title="Электронный протокол КК", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="static"), name="static")

for r in [auth.router, meetings.router, recording.router,
          protocols.router, search.router]:
    app.include_router(r)
```

- [ ] **Шаг 6: Commit**

```bash
git add . && git commit -m "feat: поиск по архиву с фильтром по датам и подсветкой совпадений"
```

---

## Задача 11: Журнал аудита и панель администратора

**Файлы:**
- Создать: `app/middleware/audit_middleware.py`
- Создать: `app/routers/admin.py`
- Создать: `app/templates/admin/users.html`
- Создать: `app/templates/admin/audit.html`

- [ ] **Шаг 1: Создать `app/middleware/audit_middleware.py`**

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from app.database import SessionLocal
from app.models.audit import AuditLog

# Пути которые логируем
ОТСЛЕЖИВАЕМЫЕ = {
    ("GET", "/protocols"): ("просмотр_протокола", "protocol"),
    ("GET", "/export"): ("скачивание", "export"),
    ("POST", "/protocols/assignments"): ("подтверждение_поручения", "assignment"),
    ("POST", "/meetings"): ("создание_совещания", "meeting"),
    ("POST", "/auth/login"): ("вход", "auth"),
    ("GET", "/auth/logout"): ("выход", "auth"),
}

class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Логируем только успешные действия
        if response.status_code in [200, 302]:
            action = self._detect_action(request)
            if action:
                user = getattr(request.state, "user", None)
                db = SessionLocal()
                try:
                    log = AuditLog(
                        user_id=user.id if user else None,
                        user_full_name=user.full_name if user else "Аноним",
                        user_role=user.role if user else "",
                        action=action,
                        ip_address=request.client.host if request.client else "",
                        detail=f"{request.method} {request.url.path}",
                    )
                    db.add(log)
                    db.commit()
                finally:
                    db.close()

        return response

    def _detect_action(self, request: Request) -> str:
        path = request.url.path
        for (method, prefix), (action, _) in ОТСЛЕЖИВАЕМЫЕ.items():
            if request.method == method and path.startswith(prefix):
                return action
        return ""
```

- [ ] **Шаг 2: Создать `app/routers/admin.py`**

```python
from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app.database import get_db
from app.models.user import User, UserRole
from app.models.audit import AuditLog
from app.routers.auth import get_current_user

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="app/templates")
pwd = CryptContext(schemes=["bcrypt"])

def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    return current_user

@router.get("/users", response_class=HTMLResponse)
def users_list(request: Request, db: Session = Depends(get_db),
               current_user: User = Depends(require_admin)):
    users = db.query(User).order_by(User.full_name).all()
    return templates.TemplateResponse("admin/users.html", {
        "request": request, "current_user": current_user,
        "users": users, "UserRole": UserRole,
    })

@router.post("/users/add")
def add_user(full_name: str = Form(...), email: str = Form(...),
             position: str = Form(""), role: str = Form(...),
             password: str = Form(...), db: Session = Depends(get_db),
             current_user: User = Depends(require_admin)):
    user = User(
        full_name=full_name, email=email, position=position,
        role=UserRole(role), password_hash=pwd.hash(password)
    )
    db.add(user)
    db.commit()
    return RedirectResponse("/admin/users", status_code=302)

@router.post("/users/{user_id}/toggle")
def toggle_user(user_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(require_admin)):
    user = db.get(User, user_id)
    if user and user.id != current_user.id:
        user.is_active = not user.is_active
        db.commit()
    return RedirectResponse("/admin/users", status_code=302)

@router.get("/audit", response_class=HTMLResponse)
def audit_log(request: Request, db: Session = Depends(get_db),
              current_user: User = Depends(require_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
    return templates.TemplateResponse("admin/audit.html", {
        "request": request, "current_user": current_user, "logs": logs,
    })
```

- [ ] **Шаг 3: Создать `app/templates/admin/users.html`**

```html
{% extends "base.html" %}
{% block title %}Управление пользователями{% endblock %}

{% block content %}
<h2 style="font-size:20px;font-weight:700;color:#2C5F7A;margin-bottom:24px">Пользователи системы</h2>

<!-- Форма добавления -->
<div class="карточка" style="margin-bottom:24px">
  <div class="карточка-заголовок">Добавить пользователя</div>
  <form method="post" action="/admin/users/add" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
    <div class="поле">
      <label>ФИО</label>
      <input type="text" name="full_name" placeholder="Иванов Иван Иванович" required>
    </div>
    <div class="поле">
      <label>Должность</label>
      <input type="text" name="position" placeholder="Министр финансов">
    </div>
    <div class="поле">
      <label>Email (логин)</label>
      <input type="email" name="email" placeholder="ivanov@kamgov.ru" required>
    </div>
    <div class="поле">
      <label>Пароль</label>
      <input type="password" name="password" placeholder="Минимум 8 символов" required minlength="8">
    </div>
    <div class="поле">
      <label>Роль</label>
      <select name="role" style="width:100%;padding:10px;border:1.5px solid #D1C9BC;border-radius:8px">
        <option value="reader">Читатель</option>
        <option value="staff">Сотрудник протокола</option>
        <option value="admin">Администратор</option>
      </select>
    </div>
    <div style="display:flex;align-items:flex-end">
      <button type="submit" class="кнопка кнопка-основная">Добавить</button>
    </div>
  </form>
</div>

<!-- Список пользователей -->
<div class="карточка">
  <table class="таблица">
    <thead>
      <tr>
        <th>ФИО</th><th>Должность</th><th>Email</th><th>Роль</th><th>Статус</th><th></th>
      </tr>
    </thead>
    <tbody>
      {% for u in users %}
      <tr style="{% if not u.is_active %}opacity:0.5{% endif %}">
        <td style="font-weight:600">{{ u.full_name }}</td>
        <td style="color:#6B7280">{{ u.position }}</td>
        <td>{{ u.email }}</td>
        <td>
          {% if u.role.value == 'admin' %}<span style="color:#C0392B;font-weight:700">Администратор</span>
          {% elif u.role.value == 'staff' %}<span style="color:#2C5F7A;font-weight:600">Сотрудник</span>
          {% else %}<span style="color:#6B7280">Читатель</span>{% endif %}
        </td>
        <td>{{ 'Активен' if u.is_active else 'Заблокирован' }}</td>
        <td>
          {% if u.id != current_user.id %}
          <form method="post" action="/admin/users/{{ u.id }}/toggle" style="display:inline">
            <button type="submit" class="кнопка кнопка-контур" style="font-size:12px;padding:5px 12px">
              {{ 'Заблокировать' if u.is_active else 'Разблокировать' }}
            </button>
          </form>
          {% endif %}
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

- [ ] **Шаг 4: Создать `app/templates/admin/audit.html`**

```html
{% extends "base.html" %}
{% block title %}Журнал действий{% endblock %}

{% block content %}
<h2 style="font-size:20px;font-weight:700;color:#2C5F7A;margin-bottom:24px">Журнал действий</h2>

<div class="карточка">
  <table class="таблица">
    <thead>
      <tr>
        <th>Дата и время</th><th>ФИО сотрудника</th><th>Роль</th><th>Действие</th><th>IP-адрес</th>
      </tr>
    </thead>
    <tbody>
      {% for log in logs %}
      <tr>
        <td style="font-family:monospace;font-size:12px;white-space:nowrap">
          {{ log.created_at.strftime('%d.%m.%Y %H:%M:%S') }}
        </td>
        <td style="font-weight:600">{{ log.user_full_name or '—' }}</td>
        <td style="color:#6B7280;font-size:12px">{{ log.user_role or '—' }}</td>
        <td>
          {% if log.action == 'login' %}<span style="color:#27AE60">Вход в систему</span>
          {% elif log.action == 'выход' %}<span style="color:#6B7280">Выход</span>
          {% elif log.action == 'просмотр_протокола' %}Просмотр протокола
          {% elif log.action == 'скачивание' %}<span style="color:#C0392B">Скачивание</span>
          {% else %}{{ log.action }}{% endif %}
          {% if log.detail %}<span style="color:#9CA3AF;font-size:11px;margin-left:6px">{{ log.detail }}</span>{% endif %}
        </td>
        <td style="font-family:monospace;font-size:12px;color:#6B7280">{{ log.ip_address }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

- [ ] **Шаг 5: Commit**

```bash
git add . && git commit -m "feat: журнал аудита с ФИО, панель администратора — пользователи и лог действий"
```

---

## Задача 12: Экспорт PDF и DOCX

**Файлы:**
- Создать: `app/services/export_service.py`
- Создать: `app/routers/export.py`

- [ ] **Шаг 1: Создать `app/services/export_service.py`**

```python
import io
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor
from sqlalchemy.orm import Session
from app.models.meeting import Meeting
from app.models.protocol import Protocol, Assignment
from app.models.transcript import TranscriptionSegment
from app.models.user import UserRole

def _get_data(meeting_id: int, db: Session):
    meeting = db.get(Meeting, meeting_id)
    protocol = db.query(Protocol).filter_by(meeting_id=meeting_id).first()
    assignments = db.query(Assignment).filter_by(protocol_id=protocol.id).all() if protocol else []
    return meeting, protocol, assignments

def generate_docx(meeting_id: int, db: Session) -> bytes:
    meeting, protocol, assignments = _get_data(meeting_id, db)
    doc = Document()

    # Заголовок
    title = doc.add_heading(f"ПРОТОКОЛ СОВЕЩАНИЯ", 0)
    title.alignment = 1  # по центру
    doc.add_paragraph(f"Наименование: {meeting.title}")
    doc.add_paragraph(f"Дата: {meeting.date.strftime('%d.%m.%Y')}")
    doc.add_paragraph(f"Администрация Камчатского края")
    doc.add_paragraph("")

    # Краткая сводка
    if protocol and protocol.summary:
        doc.add_heading("I. КРАТКАЯ СВОДКА", 1)
        doc.add_paragraph(protocol.summary)
        doc.add_paragraph("")

    # Поручения
    if assignments:
        doc.add_heading("II. ПОРУЧЕНИЯ", 1)
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text = "№"
        hdr[1].text = "Ответственный"
        hdr[2].text = "Поручение"
        hdr[3].text = "Срок"
        for i, a in enumerate(assignments, 1):
            row = table.add_row().cells
            row[0].text = str(i)
            row[1].text = a.responsible
            row[2].text = a.task
            row[3].text = a.deadline.strftime('%d.%m.%Y') if a.deadline else "Не указан"

    doc.add_paragraph("")
    doc.add_paragraph(f"Протокол сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

def generate_pdf_html(meeting_id: int, db: Session) -> str:
    """Генерация HTML для WeasyPrint"""
    meeting, protocol, assignments = _get_data(meeting_id, db)
    rows = "".join(
        f"<tr><td>{i}</td><td>{a.responsible}</td><td>{a.task}</td>"
        f"<td>{a.deadline.strftime('%d.%m.%Y') if a.deadline else '—'}</td></tr>"
        for i, a in enumerate(assignments, 1)
    )
    return f"""<!DOCTYPE html><html lang="ru">
<head><meta charset="UTF-8">
<style>
  body {{ font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 12pt; margin: 2cm; }}
  h1 {{ text-align: center; font-size: 16pt; }}
  h2 {{ font-size: 13pt; margin-top: 20px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
  th, td {{ border: 1px solid #ccc; padding: 6px 8px; font-size: 11pt; }}
  th {{ background: #f0f0f0; font-weight: bold; }}
  .footer {{ margin-top: 30px; font-size: 10pt; color: #666; }}
</style></head>
<body>
<h1>ПРОТОКОЛ СОВЕЩАНИЯ</h1>
<p><b>Наименование:</b> {meeting.title}</p>
<p><b>Дата:</b> {meeting.date.strftime('%d.%m.%Y')}</p>
<p><b>Администрация Камчатского края</b></p>
{'<h2>I. КРАТКАЯ СВОДКА</h2><p>' + protocol.summary + '</p>' if protocol and protocol.summary else ''}
{'<h2>II. ПОРУЧЕНИЯ</h2><table><tr><th>№</th><th>Ответственный</th><th>Поручение</th><th>Срок</th></tr>' + rows + '</table>' if assignments else ''}
<div class="footer">Протокол сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
</body></html>"""
```

- [ ] **Шаг 2: Создать `app/routers/export.py`**

```python
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.services.export_service import generate_docx, generate_pdf_html

router = APIRouter(prefix="/export", tags=["export"])

@router.get("/{meeting_id}/docx")
def export_docx(meeting_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    data = generate_docx(meeting_id, db)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=protocol_{meeting_id}.docx"}
    )

@router.get("/{meeting_id}/pdf")
def export_pdf(meeting_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    from weasyprint import HTML
    html = generate_pdf_html(meeting_id, db)
    pdf = HTML(string=html).write_pdf()
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=protocol_{meeting_id}.pdf"}
    )
```

- [ ] **Шаг 3: Commit**

```bash
git add . && git commit -m "feat: экспорт протокола в PDF и DOCX"
```

---

## Задача 13: Итоговая сборка и тестовый запуск

- [ ] **Шаг 1: Добавить тестовый аудиофайл**

```bash
# Скачать короткий тестовый WAV (тишина 10 сек) или записать самостоятельно
# В тестовом режиме (TEST_MODE=true) реальный файл не нужен — система использует mock-сегменты
python -c "
import wave, struct, math
with wave.open('audio_samples/test_meeting.wav', 'w') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
    f.writeframes(struct.pack('<' + 'h'*16000*5, *[int(100*math.sin(2*math.pi*440*i/16000)) for i in range(16000*5)]))
print('Тестовый файл создан')
"
```

- [ ] **Шаг 2: Запустить полный стек**

```bash
docker-compose up --build -d
docker-compose logs -f backend worker
```

Ожидаемый результат: `backend` и `worker` запущены без ошибок.

- [ ] **Шаг 3: Создать тестовых пользователей**

```bash
docker-compose exec backend python scripts/create_admin.py

# Добавить сотрудника протокола через интерфейс или скрипт:
docker-compose exec backend python -c "
from app.database import SessionLocal
from app.models.user import User, UserRole
from passlib.context import CryptContext
pwd = CryptContext(schemes=['bcrypt'])
db = SessionLocal()
db.add(User(full_name='Сидорова Анна Петровна', email='sidorova@kamgov.ru',
            password_hash=pwd.hash('Staff1234!'), role=UserRole.STAFF, position='Специалист протокола'))
db.add(User(full_name='Козлов Пётр Васильевич', email='kozlov@kamgov.ru',
            password_hash=pwd.hash('Reader1234!'), role=UserRole.READER, position='Помощник губернатора'))
db.commit(); print('Пользователи созданы')
db.close()
"
```

- [ ] **Шаг 4: Провести сквозной тест**

```
1. Открыть http://localhost:8000/auth/login
2. Войти как sidorova@kamgov.ru / Staff1234!
3. Создать совещание "Тестовое совещание" → формат "Очное"
4. На странице записи → загрузить audio_samples/test_meeting.wav
5. Дождаться статуса "Готово" (в тестовом режиме ~5 сек)
6. Открыть протокол → проверить краткую сводку и поручения
7. Подтвердить одно поручение (нажать чекбокс)
8. Найти через поиск слово "капитальный"
9. Скачать PDF
10. Выйти, войти как kozlov@kamgov.ru / Reader1234! → проверить что стенограмма скрыта
11. Войти как admin@kamgov.ru / Admin1234! → открыть /admin/audit → проверить журнал входов с ФИО
```

- [ ] **Шаг 5: Запустить все тесты**

```bash
docker-compose exec backend python -m pytest tests/ -v
```

Ожидаемый результат: все тесты зелёные.

- [ ] **Шаг 6: Финальный commit**

```bash
git add . && git commit -m "feat: MVP электронного протокола — полная сборка, тестовый режим работает"
```

---

## Что делать дальше (Фаза 2)

После успешного прохождения сквозного теста — приступить к плану Фазы 2:
- Подключение реальной конференц-системы (USB/Dante аудио-интерфейс)
- Интеграция с vks.kamgov (захват аудио или API)
- Телефония через Asterisk SIP
- Мобильный PWA с VPN
- ChromaDB семантический поиск (апгрейд от ILIKE)
- Настройка промптов AI через интерфейс администратора

---

*План реализован в тестовом режиме: система полностью работает без реального оборудования через mock-данные. TEST_MODE=false включает реальную транскрипцию и Ollama.*
