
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
            const elements = Array.from(
                document.querySelectorAll('*')
            );

            const scrollables = elements.filter(el => {
                const style = getComputedStyle(el);

                return (
                    el.scrollHeight > el.clientHeight + 20 ||
                    ['auto', 'scroll'].includes(style.overflowY)
                );
            });

            return {
                document: {
                    height: document.documentElement.scrollHeight,
                    bodyHeight: document.body.scrollHeight,
                    documentOverflow:
                        getComputedStyle(document.documentElement).overflowY,
                    bodyOverflow:
                        getComputedStyle(document.body).overflowY
                },

                scrollables: scrollables.map(el => {
                    const style = getComputedStyle(el);
                    const rect = el.getBoundingClientRect();

                    return {
                        tag: el.tagName,
                        id: el.id,
                        className: String(el.className).slice(0, 100),
                        overflowY: style.overflowY,
                        scrollTop: el.scrollTop,
                        scrollHeight: el.scrollHeight,
                        clientHeight: el.clientHeight,
                        top: Math.round(rect.top),
                        bottom: Math.round(rect.bottom)
                    };
                }).sort(
                    (a, b) => b.scrollHeight - a.scrollHeight
                ).slice(0, 20)
            };
        }
        """)

        print("\\n========== ALL SCROLLABLE ELEMENTS ==========")
        print(result)
        print("=============================================")

    finally:
        manager.close()


if __name__ == "__main__":
    main()
