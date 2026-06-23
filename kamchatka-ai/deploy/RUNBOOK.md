# RUNBOOK — ИИ-Ассистент Губернатора Камчатки

## Управление сервисом на VPS

```bash
# Статус
systemctl status kamchatka-ai

# Перезапуск
systemctl restart kamchatka-ai

# Логи в реальном времени
journalctl -u kamchatka-ai -f

# Логи за последний час
journalctl -u kamchatka-ai --since "1 hour ago"

# Логи из файла (ротируются автоматически)
tail -100 /opt/kamchatka-ai/logs/bot.log
```

## Первый запуск после деплоя

1. Убедиться что `.env` заполнен:
   ```bash
   cat /opt/kamchatka-ai/.env | grep -v '^#' | grep -v '^$'
   ```

2. Создать Telethon-сессию (интерактивно, **один раз**):
   ```bash
   cd /opt/kamchatka-ai
   source venv/bin/activate
   python -c "
   from telethon.sync import TelegramClient
   import os; from dotenv import load_dotenv; load_dotenv()
   c = TelegramClient('kamchatka_ai_session', int(os.getenv('TG_API_ID')), os.getenv('TG_API_HASH'))
   c.start(phone=os.getenv('TG_PHONE'))
   print('Сессия создана OK')
   "
   ```
   Потребуется ввести код из Telegram. После этого появится файл `kamchatka_ai_session.session`.

3. Включить и запустить сервис:
   ```bash
   systemctl enable kamchatka-ai
   systemctl start kamchatka-ai
   systemctl status kamchatka-ai
   ```

4. Написать `/статус` в Telegram → бот должен ответить.

## Деплой обновлений

```bash
# С локальной машины:
cd kamchatka-ai
python deploy_to_vps.py   # VPS_HOST должен быть задан в окружении

# На VPS после деплоя:
systemctl restart kamchatka-ai
journalctl -u kamchatka-ai -f
```

## Частые проблемы

| Симптом | Причина | Решение |
|---------|---------|---------|
| Бот молчит на команды | Неверный `ALLOWED_USER_IDS` в .env | Проверить Telegram user_id и перезапустить |
| Дайджест не пришёл в 07:00 | Claude API недоступен или нет сети | `journalctl -u kamchatka-ai --since "6 hours ago"` |
| `SessionPasswordNeededError` | На аккаунте Telethon включена 2FA | Пересоздать сессию с вводом пароля 2FA |
| `ANTHROPIC_API_KEY не задан` | .env не загружен | Проверить `EnvironmentFile` в systemd unit |
| Бот пишет "⚠️ Нет связи с ИИ-сервисом" | Временный сбой Anthropic API | Подождать 5–10 минут; дайджест придёт без AI |
| `UnicodeDecodeError` в логах | Кодировка терминала | Добавить `PYTHONIOENCODING=utf-8` в systemd unit |

## Тестовый ЧС-алерт (проверка без реального события)

```bash
cd /opt/kamchatka-ai
source venv/bin/activate
python -c "
from bot.alerts import format_quake_alert
msg = format_quake_alert(
    magnitude=5.5,
    place='ТЕСТ — Авачинский залив',
    time_str='12:00',
    level='ТРЕВОГА'
)
print(msg)
"
```

## Бэкап базы данных

Рекомендуется ежедневный cron:
```bash
# /etc/cron.d/kamchatka-ai-backup
0 3 * * * ubuntu sqlite3 /opt/kamchatka-ai/kamchatka_ai.db ".dump" > /opt/kamchatka-ai/backups/$(date +\%Y-\%m-\%d).sql && find /opt/kamchatka-ai/backups/ -mtime +7 -delete
```

Вручную:
```bash
mkdir -p /opt/kamchatka-ai/backups
sqlite3 /opt/kamchatka-ai/kamchatka_ai.db ".dump" > /opt/kamchatka-ai/backups/manual-$(date +%Y%m%d).sql
```

## Команды бота (справка)

| Команда | Что делает |
|---------|-----------|
| `/статус` | Статус бота, режим тишины |
| `/история` | Последние 7 дайджестов |
| `/история 2026-06-22` | Дайджест за конкретную дату |
| `/поручения` | Список подтверждённых поручений |
| `/тишина` | Вкл/выкл ЧС-алерты ниже M5.5 |
| `/помощь` | Список всех команд |
| `поручаю: текст` | Зафиксировать поручение (с подтверждением) |
| _любой текст_ | Вопрос к ИИ-аналитику |
