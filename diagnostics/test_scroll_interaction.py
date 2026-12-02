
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
                () => {
                    const el = document.querySelector('#scrollview');

                    return {
                        scrollTop: el ? el.scrollTop : null,
                        scrollHeight: el ? el.scrollHeight : null,
                        cards: document.querySelectorAll(
                            'a[aria-label="Reel tile preview"]'
                        ).length
                    };
                }
            """)

            print("Before:", before)

            # Target the actual scrollable element.
            container = page.locator("#scrollview")
            box = container.bounding_box()

            if not box:
                print("Scrollview not visible.")
                break

            page.mouse.move(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2
            )

            page.mouse.wheel(0, 700)
            page.wait_for_timeout(4000)

            after = page.evaluate("""
                () => {
                    const el = document.querySelector('#scrollview');

                    return {
                        scrollTop: el ? el.scrollTop : null,
                        scrollHeight: el ? el.scrollHeight : null,
                        cards: document.querySelectorAll(
                            'a[aria-label="Reel tile preview"]'
                        ).length
                    };
                }
            """)

            print("After:", after)

    finally:
        manager.close()


if __name__ == "__main__":
    main()
