import logging
from browser import PlaywrightBrowser


class GospochtaCrawler:
    def __init__(self, config):
        self.config = config
        self.login_url = config.get("login_url")
        self.inbox_url = config.get("inbox_url")
        self.username = config.get("username")
        self.password = config.get("password")
        self.selectors = config.get("selectors", {})
        self.headless = config.get("headless", True)
        self.profile_dir = config.get("profile_dir")

    def fetch_documents(self):
        if self.config.get("test_mode", False):
            logging.info("Gospochta: тестовый режим, возвращаю пример писем")
            return [
                {
                    "source": "gospochta",
                    "id": "test-1",
                    "title": "Тестовое письмо Госпочты",
                    "sender": "Госпочта",
                    "text": "Это тестовый текст письма из Госпочты. Проверяется суммаризация и генерация отчёта.",
                    "metadata": {"test_mode": True},
                }
            ]

        if not all([self.login_url, self.inbox_url, self.username, self.password]):
            logging.warning("Gospochta: параметры авторизации или URL не заполнены. Пожалуйста, настройте config.yaml.")
            return []

        with PlaywrightBrowser(headless=self.headless, profile_dir=self.profile_dir) as browser:
            page = browser.page
            self._login(page)
            return self._collect_documents(page)

    def _login(self, page):
        logging.info("Gospochta: открываю страницу входа: %s", self.login_url)
        page.goto(self.login_url)
        page.wait_for_load_state("networkidle")

        username_selector = self.selectors.get("username")
        password_selector = self.selectors.get("password")
        submit_selector = self.selectors.get("submit")

        if username_selector and password_selector:
            page.fill(username_selector, self.username)
            page.fill(password_selector, self.password)
        if submit_selector:
            page.click(submit_selector)
        page.wait_for_load_state("networkidle")
        logging.info("Gospochta: вход завершён")

    def _collect_documents(self, page):
        logging.info("Gospochta: перехожу в папку входящих: %s", self.inbox_url)
        page.goto(self.inbox_url)
        page.wait_for_load_state("networkidle")

        item_selector = self.selectors.get("item", "a")
        document_selector = self.selectors.get("document_text", "body")

        items = page.locator(item_selector)
        count = items.count()
        documents = []

        for index in range(count):
            try:
                item = items.nth(index)
                title = item.inner_text().strip() or f"Письмо {index + 1}"
                href = item.get_attribute("href")
                if not href:
                    logging.warning("Gospochta: пропускаю элемент без href: %s", title)
                    continue
                url = page.url.rsplit("/", 1)[0] + "/" + href.lstrip("/") if href.startswith("/") else href
                logging.info("Gospochta: открываю письмо %s", title)
                page.goto(url)
                page.wait_for_load_state("domcontentloaded")
                text = self._extract_text(page, document_selector)
                documents.append({
                    "source": "gospochta",
                    "id": title,
                    "title": title,
                    "sender": "-",
                    "text": text,
                    "metadata": {"url": url},
                })
                page.go_back()
                page.wait_for_load_state("networkidle")
            except Exception:
                logging.exception("Gospochta: ошибка при обработке письма %s", title)

        return documents

    @staticmethod
    def _extract_text(page, selector):
        try:
            if selector:
                return page.locator(selector).inner_text().strip()
            return page.locator("body").inner_text().strip()
        except Exception:
            logging.exception("Gospochta: не удалось извлечь текст с помощью селектора %s", selector)
            return page.content()
