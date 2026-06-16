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
        # Implemented in Task 5
        raise NotImplementedError("Browser mode not yet implemented")
