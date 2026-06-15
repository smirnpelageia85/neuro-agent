# Электронный протокол совещаний — Администрация Камчатского края

## Быстрый старт (тестовый режим, без Docker)

### 1. Установить Python 3.12+

### 2. Установить зависимости
```bash
cd gov-protocol
pip install fastapi uvicorn sqlalchemy passlib python-jose python-multipart jinja2 pydantic-settings httpx python-docx aiofiles
```

### 3. Создать пользователей
```bash
python scripts/create_admin.py
```

### 4. Запустить сервер
```bash
uvicorn app.main:app --reload --port 8000
```

### 5. Открыть в браузере
```
http://localhost:8000
```

## Тестовые аккаунты

| Роль | Email | Пароль |
|------|-------|--------|
| Администратор | admin@kamgov.ru | Admin1234! |
| Сотрудник протокола | sidorova@kamgov.ru | Staff1234! |
| Читатель | kozlov@kamgov.ru | Reader1234! |

## Как провести тест

1. Войти как `sidorova@kamgov.ru`
2. Нажать **«+ Новое совещание»**
3. Ввести название, выбрать формат → **Создать**
4. На странице записи нажать **«Запустить тест»** → **«Подтвердить»**
5. Через 2–3 секунды страница обновится, появится транскрипция
6. Нажать **«Открыть протокол»** — краткая сводка и поручения готовы
7. Поставить чекбокс на поручении → подтвердить
8. Скачать **PDF** или **DOCX**
9. Найти через строку поиска слово **«капитальный»**
10. Войти как `admin@kamgov.ru` → **Журнал** → проверить запись входа с ФИО

## Запуск с Docker (продакшен)

```bash
cp .env.example .env
# Отредактировать .env — установить реальные пароли
docker-compose up --build -d
docker-compose exec backend python scripts/create_admin.py
```
