
import re
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config import FACEBOOK_PROFILES
from crawler.browser import BrowserManager

REEL_SELECTOR = 'a[aria-label="Reel tile preview"]'

INITIAL_WAIT_MS = 10000
LOAD_WAIT_MS = 5000
MAX_CYCLES = 20
EMPTY_LIMIT = 4


def get_reel_ids(page):
    return page.locator(REEL_SELECTOR).evaluate_all("""
        links => links.map(link => {
            const match = link.href.match(/\\/reel\\/(\\d+)/);
            return match ? match[1] : null;
        }).filter(Boolean)
    """)


def scroll_to_bottom(page):
    return page.evaluate("""
    () => {
        const elements = Array.from(
            document.querySelectorAll('*')
        );

        const candidates = elements.filter(el => {
            const style = getComputedStyle(el);

            return (
                /(auto|scroll)/.test(style.overflowY) &&
                el.scrollHeight > el.clientHeight + 100 &&
                el.clientHeight > 100
            );
        });

        candidates.sort((a, b) =>
            (b.scrollHeight - b.clientHeight) -
            (a.scrollHeight - a.clientHeight)
        );

        if (candidates.length > 0) {
            const el = candidates[0];

            const before = el.scrollTop;

            el.scrollTo({
                top: el.scrollHeight,
                behavior: "instant"
            });

            return {
                method: "container",
                before,
                after: el.scrollTop,
                height: el.scrollHeight
            };
        }

        const before = window.scrollY;

        window.scrollTo({
            top: document.documentElement.scrollHeight,
            behavior: "instant"
        });

        return {
            method: "window",
            before,
            after: window.scrollY,
            height: document.documentElement.scrollHeight
        };
    }
    """)


def crawl_profile(page, profile_url):
    print("\n" + "=" * 65)
    print("PROFILE:", profile_url)
    print("=" * 65)

    try:
        page.goto(
            profile_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        print("Waiting for initial Reels...")
        page.wait_for_timeout(INITIAL_WAIT_MS)

        unique_ids = set(get_reel_ids(page))

        print("Initial unique Reels:", len(unique_ids))

        if not unique_ids:
            print("No Reels found. Check profile access.")
            return {
                "url": profile_url,
                "count": 0,
                "status": "no_reels_found"
            }

        empty_cycles = 0

        for cycle in range(1, MAX_CYCLES + 1):
            scroll_info = scroll_to_bottom(page)

            page.wait_for_timeout(LOAD_WAIT_MS)

            current_ids = set(get_reel_ids(page))
            new_ids = current_ids - unique_ids

            unique_ids.update(current_ids)

            print(
                f"Cycle {cycle}: "
                f"Visible={len(current_ids)}, "
                f"New={len(new_ids)}, "
                f"Unique total={len(unique_ids)}, "
                f"Scroll={scroll_info}"
            )

            if new_ids:
                empty_cycles = 0
            else:
                empty_cycles += 1

            if empty_cycles >= EMPTY_LIMIT:
                print("Reached stable state: no new Reels.")
                break

        status = (
            "safety_limit_reached"
            if cycle == MAX_CYCLES and empty_cycles < EMPTY_LIMIT
            else "stable_no_new_reels"
        )

        print("\nFINAL UNIQUE REELS:", len(unique_ids))
        print("STATUS:", status)

        return {
            "url": profile_url,
            "count": len(unique_ids),
            "status": status
        }

    except Exception as error:
        print("ERROR:", error)

        return {
            "url": profile_url,
            "count": 0,
            "status": "error"
        }


def main():
    manager = BrowserManager(headless=False)
    results = []

    try:
        page = manager.start()

        for index, profile_url in enumerate(
            FACEBOOK_PROFILES, start=1
        ):
            print(f"\n\nPROFILE {index}/{len(FACEBOOK_PROFILES)}")

            result = crawl_profile(page, profile_url)
            results.append(result)

            if index < len(FACEBOOK_PROFILES):
                time.sleep(3)

    finally:
        manager.close()

    print("\n\n" + "=" * 65)
    print("FINAL REEL DISCOVERY REPORT")
    print("=" * 65)

    total = 0

    for index, result in enumerate(results, start=1):
        total += result["count"]

        print(
            f"{index}. {result['url']} | "
            f"Unique Reels: {result['count']} | "
            f"Status: {result['status']}"
        )

    print("-" * 65)
    print("TOTAL UNIQUE REELS ACROSS PROFILES:", total)


if __name__ == "__main__":
    main()
