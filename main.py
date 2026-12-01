
from crawler.browser import BrowserManager


def main():

    browser_manager = BrowserManager(
        headless=False
    )

    try:

        page = browser_manager.start()

        # Open a public test website
        page.goto(
            "https://example.com",
            wait_until="domcontentloaded"
        )

        print("Page title:", page.title())

        print("Browser automation working!")

        input("Press Enter to close browser...")

    finally:

        browser_manager.close()


if __name__ == "__main__":
    main()
