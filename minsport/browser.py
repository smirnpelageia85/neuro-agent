import logging
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class PlaywrightBrowser:
    def __init__(self, headless=True, profile_dir=None):
        if sync_playwright is None:
            raise RuntimeError(
                "Playwright не установлен. Установите playwright и выполните `python -m playwright install chromium`."
            )
        self.headless = headless
        self.profile_dir = Path(profile_dir).expanduser() if profile_dir else None
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    def __enter__(self):
        self.playwright = sync_playwright().start()
        launch_args = {
            "headless": self.headless,
        }
        if self.profile_dir:
            self.profile_dir.mkdir(parents=True, exist_ok=True)
            launch_args["user_data_dir"] = str(self.profile_dir)

        self.browser = self.playwright.chromium.launch(**launch_args)
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if self.page:
                self.page.close()
        except Exception:
            logging.exception("Ошибка при закрытии страницы Playwright")
        try:
            if self.context:
                self.context.close()
        except Exception:
            logging.exception("Ошибка при закрытии контекста Playwright")
        try:
            if self.browser:
                self.browser.close()
        except Exception:
            logging.exception("Ошибка при закрытии браузера Playwright")
        if self.playwright:
            try:
                self.playwright.stop()
            except Exception:
                logging.exception("Ошибка при остановке Playwright")
