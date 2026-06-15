# ЕСЭД Дело: Агент расписывания входящих — План реализации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Агент на Playwright + реальный Chrome, который открывает ЕСЭД Дело под профилем пользователя и автоматически создаёт резолюцию для каждого нерасписанного входящего документа, назначая исполнителя по таблице «отправитель → сотрудник».

**Architecture:** Новый модуль `esed_router.py` в папке `minsport/`. Чистая логика (загрузка правил, сопоставление отправителя) покрыта юнит-тестами. Браузерная автоматизация — Playwright с `launch_persistent_context` и `channel="chrome"`, что позволяет использовать существующий Chrome-профиль без хранения пароля. Конфигурация (URL, профиль, селекторы) — в `config.yaml`.

**Tech Stack:** Python 3.10+, Playwright (Python), PyYAML, pytest

---

## Структура файлов

| Файл | Действие | Назначение |
|------|----------|-----------|
| `minsport/esed_router.py` | Создать | Основной модуль: загрузка правил, браузерная автоматизация, цикл расписывания |
| `minsport/routing_rules.yaml` | Создать | Таблица: отправитель → исполнитель |
| `minsport/config.yaml` | Изменить | Добавить секцию `esed_router` с URL, профилем Chrome, селекторами |
| `minsport/run_router.bat` | Создать | Запуск агента одной командой |
| `minsport/tests/test_esed_router.py` | Создать | Юнит-тесты для логики загрузки правил и сопоставления |
| `minsport/tests/__init__.py` | Создать | Пустой, нужен для pytest |

---

## Task 1: Скаффолдинг — файлы конфигурации и запуска

**Files:**
- Create: `minsport/routing_rules.yaml`
- Modify: `minsport/config.yaml`
- Create: `minsport/run_router.bat`
- Create: `minsport/tests/__init__.py`

- [ ] **Step 1: Создать `minsport/routing_rules.yaml`**

```yaml
# Таблица маршрутизации: отправитель → исполнитель
# sender — подстрока из поля "Корреспондент" в ЕСЭД Дело (регистр не важен)
# executor — ФИО точно как в справочнике ЕСЭД Дело
rules:
  - sender: "Министерство финансов РФ"
    executor: "Иванов Иван Иванович"
  - sender: "Правительство Камчатского края"
    executor: "Петрова Мария Сергеевна"
  - sender: "Росспорт"
    executor: "Сидоров Алексей Петрович"

# Исполнитель по умолчанию для неизвестных отправителей.
# Установить null чтобы пропускать неизвестных отправителей.
default_executor: null
```

- [ ] **Step 2: Добавить секцию `esed_router` в конец `minsport/config.yaml`**

Дописать в конец файла (после секции `logging:`):

```yaml

esed_router:
  inbox_url: "http://ЗАМЕНИТЕ-НА-РЕАЛЬНЫЙ-URL/web-delo/"
  # Путь к папке профилей Chrome. Найти: chrome://version → "Путь к профилю"
  # Берём родительскую папку (без "Default" на конце)
  chrome_profile_dir: "C:/Users/ЗАМЕНИТЕ/AppData/Local/Google/Chrome/User Data"
  chrome_profile: "Default"
  routing_rules: "routing_rules.yaml"
  log_file: "logs/esed_router.log"
  test_mode: false
  selectors:
    # Заполнить после Task 4 (инспекция интерфейса)
    inbox_items: ""
    sender_field: ""
    resolution_button: ""
    executor_input: ""
    save_button: ""
    resolution_exists: ""
```

- [ ] **Step 3: Создать `minsport/run_router.bat`**

```bat
@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Запуск агента расписывания входящих...
python esed_router.py %*
pause
```

- [ ] **Step 4: Создать `minsport/tests/__init__.py`**

Пустой файл. Создать командой:

```bash
cd minsport
mkdir tests 2>nul
type nul > tests/__init__.py
```

- [ ] **Step 5: Создать папку для логов**

```bash
cd minsport
mkdir logs 2>nul
```

- [ ] **Step 6: Коммит**

```bash
git add minsport/routing_rules.yaml minsport/config.yaml minsport/run_router.bat minsport/tests/__init__.py
git commit -m "feat(esed-router): scaffold config and launcher files"
```

---

## Task 2: Чистая логика — загрузка правил и сопоставление отправителя (TDD)

**Files:**
- Create: `minsport/esed_router.py` (только функции `load_rules` и `match_executor`)
- Create: `minsport/tests/test_esed_router.py`

- [ ] **Step 1: Написать падающие тесты в `minsport/tests/test_esed_router.py`**

```python
import pytest
import yaml
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from esed_router import load_rules, match_executor


@pytest.fixture
def rules_file(tmp_path):
    data = {
        "rules": [
            {"sender": "Министерство финансов РФ", "executor": "Иванов Иван Иванович"},
            {"sender": "Росспорт", "executor": "Петрова Мария Сергеевна"},
        ],
        "default_executor": None,
    }
    path = tmp_path / "routing_rules.yaml"
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


@pytest.fixture
def rules_file_with_default(tmp_path):
    data = {
        "rules": [
            {"sender": "Росспорт", "executor": "Петрова Мария Сергеевна"},
        ],
        "default_executor": "Сидоров Алексей Петрович",
    }
    path = tmp_path / "routing_rules.yaml"
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


def test_load_rules_returns_dict(rules_file):
    result = load_rules(rules_file)
    assert isinstance(result, dict)


def test_load_rules_has_rules_list(rules_file):
    result = load_rules(rules_file)
    assert "rules" in result
    assert len(result["rules"]) == 2


def test_match_executor_exact_match(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("Министерство финансов РФ", rules) == "Иванов Иван Иванович"


def test_match_executor_case_insensitive(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("министерство финансов рф", rules) == "Иванов Иван Иванович"


def test_match_executor_partial_match(rules_file):
    # Поле корреспондента может содержать доп. текст: "Росспорт (г. Москва)"
    rules = load_rules(rules_file)
    assert match_executor("Росспорт (г. Москва)", rules) == "Петрова Мария Сергеевна"


def test_match_executor_unknown_returns_none(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("Неизвестная организация", rules) is None


def test_match_executor_uses_default(rules_file_with_default):
    rules = load_rules(rules_file_with_default)
    assert match_executor("Неизвестная организация", rules) == "Сидоров Алексей Петрович"


def test_match_executor_empty_sender(rules_file):
    rules = load_rules(rules_file)
    assert match_executor("", rules) is None
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd minsport
python -m pytest tests/test_esed_router.py -v
```

Ожидаемый результат: `ModuleNotFoundError: No module named 'esed_router'`

- [ ] **Step 3: Создать `minsport/esed_router.py` с функциями `load_rules` и `match_executor`**

```python
import logging
import sys
from pathlib import Path

import yaml


def load_rules(rules_path: str) -> dict:
    path = Path(rules_path)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent / path
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data


def match_executor(sender: str, rules_data: dict) -> str | None:
    if not sender:
        return rules_data.get("default_executor")
    sender_lower = sender.lower().strip()
    for rule in rules_data.get("rules", []):
        rule_sender = rule.get("sender", "").lower().strip()
        if rule_sender and (rule_sender in sender_lower or sender_lower in rule_sender):
            return rule["executor"]
    return rules_data.get("default_executor")
```

- [ ] **Step 4: Прогнать тесты — все должны пройти**

```bash
cd minsport
python -m pytest tests/test_esed_router.py -v
```

Ожидаемый результат: `8 passed`

- [ ] **Step 5: Коммит**

```bash
git add minsport/esed_router.py minsport/tests/test_esed_router.py
git commit -m "feat(esed-router): add rule loader and executor matcher with tests"
```

---

## Task 3: Класс EsedRouter — тестовый режим (TDD)

**Files:**
- Modify: `minsport/esed_router.py` (добавить класс `EsedRouter`)
- Modify: `minsport/tests/test_esed_router.py` (добавить тесты класса)

- [ ] **Step 1: Дописать тесты класса в `minsport/tests/test_esed_router.py`**

Добавить в конец файла:

```python
from esed_router import EsedRouter


@pytest.fixture
def router_test_mode(rules_file):
    config = {
        "test_mode": True,
        "routing_rules": rules_file,
        "inbox_url": "",
        "chrome_profile_dir": "",
        "chrome_profile": "Default",
        "log_file": "",
        "selectors": {},
    }
    return EsedRouter(config)


def test_router_test_mode_runs_without_browser(router_test_mode):
    # Не должно упасть и не должно открывать браузер
    results = router_test_mode.run()
    assert isinstance(results, list)


def test_router_test_mode_returns_processed_docs(router_test_mode):
    results = router_test_mode.run()
    # Все известные отправители должны быть расписаны
    statuses = {r["id"]: r["status"] for r in results}
    assert statuses.get("test-1") == "assigned"
    assert statuses.get("test-2") == "skipped"
```

- [ ] **Step 2: Убедиться что тесты падают**

```bash
cd minsport
python -m pytest tests/test_esed_router.py::test_router_test_mode_runs_without_browser -v
```

Ожидаемый результат: `ImportError` или `AttributeError`

- [ ] **Step 3: Добавить класс `EsedRouter` в `minsport/esed_router.py`**

Дописать в конец файла (после функции `match_executor`):

```python
class EsedRouter:
    _TEST_DOCUMENTS = [
        {"id": "test-1", "sender": "Министерство финансов РФ"},
        {"id": "test-2", "sender": "Неизвестная организация"},
    ]

    def __init__(self, config: dict):
        self.config = config
        self.inbox_url = config.get("inbox_url", "")
        self.chrome_profile_dir = config.get("chrome_profile_dir", "")
        self.chrome_profile = config.get("chrome_profile", "Default")
        self.rules_path = config.get("routing_rules", "routing_rules.yaml")
        self.selectors = config.get("selectors", {})
        self.test_mode = config.get("test_mode", False)
        self.rules_data = load_rules(self.rules_path)

    def run(self) -> list[dict]:
        if self.test_mode:
            return self._run_test_mode()
        return self._run_browser_mode()

    def _run_test_mode(self) -> list[dict]:
        logging.info("ESED Router: тестовый режим, браузер не открывается")
        results = []
        for doc in self._TEST_DOCUMENTS:
            executor = match_executor(doc["sender"], self.rules_data)
            if executor:
                logging.info("ТЕСТ: %s → %s", doc["id"], executor)
                results.append({"id": doc["id"], "status": "assigned", "executor": executor})
            else:
                logging.warning("ТЕСТ: %s — отправитель не найден, пропускаю", doc["id"])
                results.append({"id": doc["id"], "status": "skipped", "executor": None})
        return results

    def _run_browser_mode(self) -> list[dict]:
        from playwright.sync_api import sync_playwright
        profile_path = Path(self.chrome_profile_dir) / self.chrome_profile
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_path),
                channel="chrome",
                headless=False,
            )
            page = context.new_page()
            try:
                return self._process_inbox(page)
            finally:
                context.close()
```

- [ ] **Step 4: Прогнать тесты**

```bash
cd minsport
python -m pytest tests/test_esed_router.py -v
```

Ожидаемый результат: `10 passed`

- [ ] **Step 5: Коммит**

```bash
git add minsport/esed_router.py minsport/tests/test_esed_router.py
git commit -m "feat(esed-router): add EsedRouter class with test mode"
```

---

## Task 4: Инспекция интерфейса ДЕЛО-WEB (ручной шаг)

> **Этот шаг выполняется вручную.** Откройте Chrome с вашим профилем, зайдите в ДЕЛО-WEB и снимите CSS-селекторы через DevTools (F12).

**Files:**
- Modify: `minsport/config.yaml` (заполнить секцию `selectors`)

- [ ] **Step 1: Открыть DevTools в Chrome (F12)**

- [ ] **Step 2: Найти селектор для строк списка входящих**

В разделе "Входящие" — навести на строку документа в списке, правой кнопкой → "Просмотр кода". Скопировать CSS-селектор. Записать в `config.yaml` → `esed_router.selectors.inbox_items`.

- [ ] **Step 3: Найти селектор поля "Корреспондент"**

Открыть любой входящий документ. Найти поле с именем отправителя. Записать в `selectors.sender_field`.

- [ ] **Step 4: Найти селектор кнопки/ссылки "Резолюция"**

На странице открытого документа найти кнопку или ссылку для создания резолюции. Записать в `selectors.resolution_button`.

- [ ] **Step 5: Найти селектор поля исполнителя в форме резолюции**

Нажать кнопку резолюции, найти поле для ввода исполнителя. Записать в `selectors.executor_input`.

- [ ] **Step 6: Найти селектор кнопки сохранения резолюции**

Найти кнопку "Сохранить" / "ОК" в форме резолюции. Записать в `selectors.save_button`.

- [ ] **Step 7: Найти признак уже существующей резолюции**

В документе где уже есть резолюция — найти элемент который её обозначает (иконка, блок, надпись). Записать в `selectors.resolution_exists`.

- [ ] **Step 8: Обновить `minsport/config.yaml` с реальными селекторами**

Пример заполненной секции (ваши значения будут другими):

```yaml
  selectors:
    inbox_items: "tr.document-row td a"
    sender_field: ".field-correspondent span"
    resolution_button: "a[title='Создать резолюцию']"
    executor_input: "input#executor-search"
    save_button: "button.save-resolution"
    resolution_exists: ".resolution-block"
```

- [ ] **Step 9: Коммит**

```bash
git add minsport/config.yaml
git commit -m "config: add real DELO-WEB CSS selectors for esed_router"
```

---

## Task 5: Обход входящих и создание резолюций

**Files:**
- Modify: `minsport/esed_router.py` (добавить метод `_process_inbox` и вспомогательные методы)

- [ ] **Step 1: Добавить метод `_process_inbox` и вспомогательные методы в класс `EsedRouter`**

Дописать внутрь класса `EsedRouter` (после метода `_run_browser_mode`):

```python
    def _process_inbox(self, page) -> list[dict]:
        logging.info("Открываю входящие: %s", self.inbox_url)
        page.goto(self.inbox_url)
        page.wait_for_load_state("networkidle")

        inbox_selector = self.selectors.get("inbox_items", "a")
        items = page.locator(inbox_selector)
        count = items.count()
        logging.info("Найдено документов в папке: %d", count)

        results = []
        for i in range(count):
            doc_id = f"Документ {i + 1}"
            try:
                item = page.locator(inbox_selector).nth(i)
                doc_id = item.inner_text().strip() or doc_id
                item.click()
                page.wait_for_load_state("networkidle")

                if self._has_resolution(page):
                    logging.info("%s: резолюция уже есть, пропускаю", doc_id)
                    results.append({"id": doc_id, "status": "skipped", "executor": None})
                    page.go_back()
                    page.wait_for_load_state("networkidle")
                    continue

                sender = self._get_sender(page)
                executor = match_executor(sender, self.rules_data)

                if executor is None:
                    logging.warning("%s: отправитель '%s' не в таблице, пропускаю", doc_id, sender)
                    results.append({"id": doc_id, "status": "skipped", "executor": None})
                    page.go_back()
                    page.wait_for_load_state("networkidle")
                    continue

                self._create_resolution(page, executor)
                logging.info("%s: расписан → %s", doc_id, executor)
                results.append({"id": doc_id, "status": "assigned", "executor": executor})
                page.go_back()
                page.wait_for_load_state("networkidle")

            except Exception:
                logging.exception("Ошибка при обработке: %s", doc_id)
                results.append({"id": doc_id, "status": "error", "executor": None})
                try:
                    page.go_back()
                    page.wait_for_load_state("networkidle")
                except Exception:
                    pass

        assigned = sum(1 for r in results if r["status"] == "assigned")
        skipped = sum(1 for r in results if r["status"] == "skipped")
        errors = sum(1 for r in results if r["status"] == "error")
        logging.info("Итого: расписано %d, пропущено %d, ошибок %d", assigned, skipped, errors)
        return results

    def _has_resolution(self, page) -> bool:
        selector = self.selectors.get("resolution_exists", "")
        if not selector:
            return False
        return page.locator(selector).count() > 0

    def _get_sender(self, page) -> str:
        selector = self.selectors.get("sender_field", "")
        if not selector:
            return ""
        try:
            return page.locator(selector).first.inner_text().strip()
        except Exception:
            logging.warning("Не удалось прочитать отправителя через селектор: %s", selector)
            return ""

    def _create_resolution(self, page, executor: str) -> None:
        resolution_btn = self.selectors.get("resolution_button", "")
        executor_input = self.selectors.get("executor_input", "")
        save_btn = self.selectors.get("save_button", "")

        page.locator(resolution_btn).click()
        page.wait_for_load_state("domcontentloaded")

        field = page.locator(executor_input)
        field.click()
        field.fill(executor)
        # Ждём автодополнение / поиск по справочнику
        page.wait_for_timeout(1500)
        page.keyboard.press("Enter")
        page.wait_for_timeout(500)

        page.locator(save_btn).click()
        page.wait_for_load_state("networkidle")
```

- [ ] **Step 2: Убедиться что существующие тесты всё ещё проходят**

```bash
cd minsport
python -m pytest tests/test_esed_router.py -v
```

Ожидаемый результат: `10 passed`

- [ ] **Step 3: Коммит**

```bash
git add minsport/esed_router.py
git commit -m "feat(esed-router): add inbox processing and resolution creation"
```

---

## Task 6: Точка входа — запуск из командной строки

**Files:**
- Modify: `minsport/esed_router.py` (добавить блок `if __name__ == "__main__"`)

- [ ] **Step 1: Дописать в конец `minsport/esed_router.py`**

```python
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ЕСЭД Дело: агент расписывания входящих")
    parser.add_argument("--test-mode", action="store_true", help="Тестовый режим без браузера")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(script_dir))
    from config import load_config

    cfg = load_config(str(script_dir / "config.yaml"))
    router_cfg = cfg.get("esed_router", {})

    if args.test_mode:
        router_cfg["test_mode"] = True

    log_file = router_cfg.get("log_file", "logs/esed_router.log")
    log_path = Path(log_file)
    if not log_path.is_absolute():
        log_path = script_dir / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(str(log_path), encoding="utf-8"),
        ],
    )

    logging.info("=== Агент расписывания входящих запущен ===")
    router = EsedRouter(router_cfg)
    router.run()
    logging.info("=== Завершено ===")
```

- [ ] **Step 2: Проверить тестовый режим из командной строки**

```bash
cd minsport
python esed_router.py --test-mode
```

Ожидаемый вывод (примерно):
```
2026-06-15 10:00:00 [INFO] === Агент расписывания входящих запущен ===
2026-06-15 10:00:00 [INFO] ESED Router: тестовый режим, браузер не открывается
2026-06-15 10:00:00 [INFO] ТЕСТ: test-1 → Иванов Иван Иванович
2026-06-15 10:00:00 [WARNING] ТЕСТ: test-2 — отправитель не найден, пропускаю
2026-06-15 10:00:00 [INFO] === Завершено ===
```

- [ ] **Step 3: Убедиться что тесты не сломались**

```bash
cd minsport
python -m pytest tests/test_esed_router.py -v
```

Ожидаемый результат: `10 passed`

- [ ] **Step 4: Коммит**

```bash
git add minsport/esed_router.py
git commit -m "feat(esed-router): add CLI entry point with --test-mode flag"
```

---

## Task 7: Финальная проверка и запуск на реальной системе

> **Выполнять только после Task 4** (когда селекторы заполнены в config.yaml).

**Files:** нет изменений

- [ ] **Step 1: Убедиться что Chrome открыт и вы авторизованы в ДЕЛО-WEB**

Открыть Chrome вручную, зайти в ЕСЭД Дело, убедиться что сессия активна.

- [ ] **Step 2: Убедиться что в config.yaml заполнены реальные значения**

```yaml
esed_router:
  inbox_url: "http://РЕАЛЬНЫЙ-URL/..."   # не пустое
  chrome_profile_dir: "C:/Users/..."      # не пустое, реальный путь
  selectors:
    inbox_items: "..."                     # не пустое
    sender_field: "..."                    # не пустое
    resolution_button: "..."               # не пустое
    executor_input: "..."                  # не пустое
    save_button: "..."                     # не пустое
```

- [ ] **Step 3: Первый запуск — убедиться что браузер открывается**

```bash
cd minsport
python esed_router.py
```

Chrome откроется, перейдёт в папку входящих. Если браузер не открывается — проверить путь `chrome_profile_dir`.

- [ ] **Step 4: Проверить лог после запуска**

```bash
type minsport\logs\esed_router.log
```

Убедиться что документы найдены и расписаны (или пропущены с понятными причинами).

- [ ] **Step 5: Проверить в ЕСЭД Дело что резолюции созданы**

Зайти в один из обработанных документов и убедиться что поручение появилось у исполнителя.

- [ ] **Step 6: Коммит если были правки по результатам теста**

```bash
git add minsport/config.yaml minsport/esed_router.py
git commit -m "fix(esed-router): adjust selectors after real-system test"
```

---

## Итоговая структура

После завершения всех задач:

```
minsport/
├── esed_router.py          ✅ агент расписывания
├── routing_rules.yaml      ✅ таблица маршрутизации (заполнить реальными ФИО)
├── run_router.bat          ✅ запуск одной командой
├── config.yaml             ✅ добавлена секция esed_router
├── logs/
│   └── esed_router.log     ✅ создаётся автоматически
└── tests/
    ├── __init__.py
    └── test_esed_router.py ✅ 10 юнит-тестов
```

**Запуск:**
- Тест без браузера: `python esed_router.py --test-mode`
- Реальный запуск: `run_router.bat` или `python esed_router.py`
