
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from crawler.browser import BrowserManager


def inspect(page, label):
    result = page.evaluate("""
    () => {
        const links = Array.from(
            document.querySelectorAll(
                'a[aria-label="Reel tile preview"]'
            )
        );

        const containers = Array.from(
            document.querySelectorAll('*')
        ).filter(el => {
            const style = getComputedStyle(el);
            return (
                ['auto', 'scroll'].includes(style.overflowY) &&
                el.scrollHeight > el.clientHeight + 50
            );
        });

        return {
            reelCount: links.length,
            reelIds: links.map(link => {
                const match = link.href.match(/\\/reel\\/(\\d+)/);
                return match ? match[1] : null;
            }),
            windowScrollY: window.scrollY,
            documentHeight: document.documentElement.scrollHeight,
            scrollContainers: containers.map(el => ({
                id: el.id,
                role: el.getAttribute('role'),
                scrollTop: el.scrollTop,
                scrollHeight: el.scrollHeight,
                clientHeight: el.clientHeight
            })).slice(0, 5)
        };
    }
    """)

    print(f"\\n========== {label} ==========")
    print(result)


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
        inspect(page, "BEFORE SCROLL")

        # Use a single controlled wheel movement.
        page.mouse.wheel(0, 700)
        page.wait_for_timeout(5000)

        inspect(page, "AFTER SCROLL")

    finally:
        manager.close()


if __name__ == "__main__":
    main()
