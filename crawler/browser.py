
from playwright.sync_api import sync_playwright

from config import BROWSER_PROFILE_DIR


class BrowserManager:

    def __init__(self, headless=False):

        self.headless = headless

        self.playwright = None
        self.context = None
        self.page = None

    def start(self):

        self.playwright = sync_playwright().start()

        self.context = (
            self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(BROWSER_PROFILE_DIR),
                headless=self.headless,
                viewport={
                    "width": 1366,
                    "height": 900
                }
            )
        )

        if self.context.pages:
            self.page = self.context.pages[0]
        else:
            self.page = self.context.new_page()

        print("Persistent browser session started!")

        return self.page

    def close(self):

        if self.context:
            self.context.close()

        if self.playwright:
            self.playwright.stop()

        print("Browser session closed.")
