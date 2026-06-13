# Проект: Агент ежедневного дайджеста — Минспорт

## Что делает проект

Автономный агент, который каждый день в 17:00 собирает входящие документы из **ЕСЭД Дело** и **Госпочты** через браузерную автоматизацию, суммаризирует их с помощью **Ollama qwen2.5** (локально) и сохраняет PDF-отчёт на общий сетевой диск для министра.

## Спецификация

`thoughts/shared/specs/2026-06-13-minport-daily-summary-agent.md`

## Стек

| Задача | Инструмент |
|--------|-----------|
| Браузерная автоматизация | Playwright (Python) |
| PDF текст | pdfplumber / pymupdf |
| PDF скан | pdf2image + pytesseract + Tesseract |
| Word/DOCX | python-docx |
| LLM суммаризация | Ollama qwen2.5 (локально) |
| PDF-отчёт | reportlab |
| Планировщик | Windows Task Scheduler |

## Архитектура

```
main_agent.py          — оркестратор, запускается по расписанию
esed.py                — Playwright-краулер ЕСЭД Дело
gospochta.py           — Playwright-краулер Госпочты
extractor.py           — извлечение текста (PDF/OCR/DOCX/HTML)
summarizer.py          — Ollama API
report_builder.py      — генерация PDF
config.yaml            — настройки (пути, учётные данные, параметры)
```

## Ключевые ограничения

- ЕСЭД Дело и Госпочта: только браузерный доступ, нет API
- Все данные остаются в локальной сети министерства
- Ollama запущен локально — интернет не нужен
- Язык промптов и отчёта: русский

## Доступные скиллы

- `/systematic-debugging` — отладка Playwright и парсинга
- `/test-driven-development` — TDD для надёжности агента
- `/verification-before-completion` — проверка перед сдачей
- `/writing-plans` + `/executing-plans` — планирование и выполнение
- `/subagent-driven-development` — параллельная разработка
- `/brainstorming` — мозговой штурм по сложным вопросам
- `/dispatching-parallel-agents` — параллельная обработка документов
- `/discovery-interview` — интервью для новых фич
