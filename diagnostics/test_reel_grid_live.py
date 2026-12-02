
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from crawler.browser import BrowserManager
from extractors.reel_grid_extractor import ReelGridExtractor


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

        extractor = ReelGridExtractor(page)

        reels = extractor.extract()

        print("\n========== EXTRACTION SUMMARY ==========")
        print("Unique visible Reels:", len(reels))

        for reel in reels:
            print(
                reel["post_id"],
                reel["grid_metadata"]["visible_count_text"],
                reel["permalink"]
            )

        print("========================================")

    finally:
        manager.close()


if __name__ == "__main__":
    main()
