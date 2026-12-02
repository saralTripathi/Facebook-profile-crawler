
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

        for iteration in range(1, 4):

            print(f"\n========== TEST {iteration} ==========")

            before = page.evaluate("""
                () => ({
                    windowY: window.scrollY,
                    cards: document.querySelectorAll(
                        'a[aria-label="Reel tile preview"]'
                    ).length,
                    scrollviewTop:
                        document.querySelector('#scrollview')?.scrollTop,
                    scrollviewHeight:
                        document.querySelector('#scrollview')?.scrollHeight
                })
            """)

            print("Before:", before)

            # Reproduce the earlier successful experiment:
            # Do not move the mouse first.
            page.mouse.wheel(0, 700)
            page.wait_for_timeout(4000)

            after = page.evaluate("""
                () => ({
                    windowY: window.scrollY,
                    cards: document.querySelectorAll(
                        'a[aria-label="Reel tile preview"]'
                    ).length,
                    scrollviewTop:
                        document.querySelector('#scrollview')?.scrollTop,
                    scrollviewHeight:
                        document.querySelector('#scrollview')?.scrollHeight
                })
            """)

            print("After:", after)

    finally:
        manager.close()


if __name__ == "__main__":
    main()
