
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from crawler.browser import BrowserManager


def main():
    manager = BrowserManager(headless=False)

    try:
        page = manager.start()

        page.goto(
            "https://www.facebook.com/TinyTrouble3/reels/",
            wait_until="domcontentloaded",
            timeout=60000
        )

        page.wait_for_timeout(5000)

        container = page.locator("#scrollview")

        print("Initial Reel cards:", page.locator(
            'a[aria-label="Reel tile preview"]'
        ).count())

        for iteration in range(1, 6):

            print(f"\n========== SCROLL {iteration} ==========")

            container.evaluate("""
                el => {
                    el.scrollBy({
                        top: 350,
                        behavior: 'smooth'
                    });
                }
            """)

            page.wait_for_timeout(3000)

            print(
                "Scroll position:",
                container.evaluate("(el) => el.scrollTop")
            )

            print(
                "Scroll height:",
                container.evaluate("(el) => el.scrollHeight")
            )

            print(
                "Visible Reel cards:",
                page.locator(
                    'a[aria-label="Reel tile preview"]'
                ).count()
            )
    finally:
        manager.close()


if __name__ == "__main__":
    main()
