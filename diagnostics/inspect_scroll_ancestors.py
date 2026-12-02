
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

        result = page.evaluate("""
        () => {
            const card = document.querySelector(
                'a[aria-label="Reel tile preview"]'
            );

            if (!card) return {error: "No Reel card found"};

            const ancestors = [];
            let el = card;

            while (el && ancestors.length < 15) {
                const style = getComputedStyle(el);

                ancestors.push({
                    tag: el.tagName,
                    id: el.id,
                    role: el.getAttribute('role'),
                    overflowY: style.overflowY,
                    scrollTop: el.scrollTop,
                    scrollHeight: el.scrollHeight,
                    clientHeight: el.clientHeight,
                    rect: {
                        top: Math.round(el.getBoundingClientRect().top),
                        bottom: Math.round(el.getBoundingClientRect().bottom),
                        height: Math.round(el.getBoundingClientRect().height)
                    }
                });

                el = el.parentElement;
            }

            return {
                windowHeight: window.innerHeight,
                documentHeight: document.documentElement.scrollHeight,
                ancestors
            };
        }
        """)

        print("\\n========== REEL SCROLL ANCESTORS ==========")
        print(result)
        print("===========================================")

    finally:
        manager.close()


if __name__ == "__main__":
    main()
