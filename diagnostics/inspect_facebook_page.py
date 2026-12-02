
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

        reel_links = page.locator('a[href*="/reel/"]')

        print("\nTOTAL REEL LINKS:", reel_links.count())

        for i in range(min(reel_links.count(), 20)):
            link = reel_links.nth(i)

            print("\n" + "=" * 65)
            print("REEL CARD:", i + 1)
            print("=" * 65)

            try:
                print("HREF:", link.get_attribute("href"))
                print("TEXT:", link.inner_text(timeout=2000))

                print("\nLINK HTML:")
                print(
                    link.evaluate(
                        "(element) => element.outerHTML"
                    )[:3000]
                )

                print("\nPARENT HTML:")
                print(
                    link.evaluate(
                        "(element) => element.parentElement.outerHTML"
                    )[:4000]
                )

                print("\nGRANDPARENT TEXT:")
                print(
                    link.evaluate(
                        "(element) => "
                        "element.parentElement.parentElement.innerText"
                    )[:1000]
                )

                print("\nIMAGE INFORMATION:")

                images = link.locator("img")

                for j in range(images.count()):
                    image = images.nth(j)

                    print({
                        "alt": image.get_attribute("alt"),
                        "src": image.get_attribute("src"),
                        "srcset": image.get_attribute("srcset")
                    })

            except Exception as error:
                print("Inspection error:", error)

    except Exception as error:
        print("Diagnostic failed:", error)

    finally:
        manager.close()


if __name__ == "__main__":
    main()
