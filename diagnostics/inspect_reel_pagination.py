
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from crawler.browser import BrowserManager


REEL_SELECTOR = 'a[aria-label="Reel tile preview"]'


def inspect(page, label):
    result = page.evaluate("""
    (selector) => {
        const links = Array.from(
            document.querySelectorAll(selector)
        );

        const scrollview = document.querySelector("#scrollview");

        return {
            reelCount: links.length,
            reelIds: links.map(link => {
                const match = link.href.match(/\\/reel\\/(\\d+)/);
                return match ? match[1] : null;
            }).filter(Boolean),

            windowScrollY: window.scrollY,

            scrollview: scrollview ? {
                scrollTop: scrollview.scrollTop,
                scrollHeight: scrollview.scrollHeight,
                clientHeight: scrollview.clientHeight
            } : null
        };
    }
    """, REEL_SELECTOR)

    print(f"\\n========== {label} ==========")
    print("Reel count:", result["reelCount"])
    print("Reel IDs:", result["reelIds"])
    print("Window scroll:", result["windowScrollY"])
    print("Scrollview:", result["scrollview"])

    return result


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

        initial = inspect(page, "INITIAL STATE")
        previous_ids = set(initial["reelIds"])

        for attempt in range(1, 6):
            print(f"\\n========== SCROLL ATTEMPT {attempt} ==========")

            scrollview = page.locator("#scrollview")

            if scrollview.count() == 0:
                print("Scrollview not found.")
                break

            box = scrollview.bounding_box()

            if not box:
                print("Scrollview is not visible.")
                break

            # Position the mouse inside the scrolling container.
            x = box["x"] + box["width"] / 2
            y = box["y"] + box["height"] / 2

            page.mouse.move(x, y)
            page.mouse.wheel(0, 650)

            # Allow Facebook to load additional cards.
            page.wait_for_timeout(4000)

            current = inspect(page, f"AFTER ATTEMPT {attempt}")

            current_ids = set(current["reelIds"])
            new_ids = current_ids - previous_ids

            print("New Reel IDs:", sorted(new_ids))
            print("New Reels discovered:", len(new_ids))

            previous_ids.update(current_ids)

        print("\\n========== FINAL RESULT ==========")
        print("Total unique Reel IDs discovered:", len(previous_ids))

    finally:
        manager.close()


if __name__ == "__main__":
    main()
