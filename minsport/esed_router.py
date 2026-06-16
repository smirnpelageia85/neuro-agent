import logging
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
        if rule_sender and rule_sender in sender_lower:
            executor = rule.get("executor")
            if executor:
                return executor
    return rules_data.get("default_executor")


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
        from pathlib import Path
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
        page.wait_for_timeout(1500)
        page.keyboard.press("Enter")
        page.wait_for_timeout(500)

        page.locator(save_btn).click()
        page.wait_for_load_state("networkidle")


if __name__ == "__main__":
    import argparse
    import sys
    from pathlib import Path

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
