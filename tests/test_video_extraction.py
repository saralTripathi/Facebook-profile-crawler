
import json
from pathlib import Path

from crawler.browser import BrowserManager
from extractors.video_extractor import VideoExtractor


PROFILE_DIR = Path("data/profiles/alexnazarovfilm")

def main():
    records = json.loads(
        (PROFILE_DIR / "reels.json").read_text(encoding="utf-8")
    )

    reel = next(
        (item for item in records if item.get("post_id")),
        None
    )

    if not reel:
        print("No Reel record found.")
        return

    print("Testing Reel:", reel["post_id"])
    print("URL:", reel["permalink"])

    browser = BrowserManager(headless=False)

    try:
        page = browser.start()

        page.goto(
            reel["permalink"],
            wait_until="domcontentloaded",
            timeout=60000
        )

        page.wait_for_timeout(5000)

        print("Opened URL:", page.url)
        print("Page title:", page.title())

        if "/login" in page.url or "/checkpoint" in page.url:
            print("Access restricted. Stopping test.")
            return

        extractor = VideoExtractor(page)
        result = extractor.extract()

        diagnostics = page.locator("video").evaluate_all("""
            elements => elements.map(video => ({
                html: video.outerHTML.slice(0, 1500),
                attributes: Array.from(video.attributes).map(
                    attribute => attribute.name
                ),
                src_property: video.src || null,
                current_src: video.currentSrc || null,
                source_elements: video.querySelectorAll("source").length,
                has_src_object: video.srcObject !== null,
                duration: video.duration,
                ready_state: video.readyState
            }))
        """)

        print("\\n========== VIDEO ELEMENT DIAGNOSTICS ==========")
        print(json.dumps(diagnostics, indent=2))
        print("===============================================")

        resources = page.evaluate("""
            () => performance.getEntriesByType("resource")
                .filter(entry =>
                    /video|\\.mp4|fbcdn|\\.m3u8/i.test(entry.name)
                )
                .map(entry => {
                    const url = new URL(entry.name);
                    return {
                        host: url.hostname,
                        path: url.pathname.slice(0, 180),
                        query_parameter_names:
                            Array.from(url.searchParams.keys())
                    };
                })
                .slice(-30)
        """)

        print("\\n========== MEDIA RESOURCE DIAGNOSTICS ==========")
        print(json.dumps(resources, indent=2))
        print("===============================================")


        print("\n========== VIDEO EXTRACTION RESULT ==========")
        print(json.dumps(result, indent=2))
        print("=============================================")

    finally:
        browser.close()


if __name__ == "__main__":
    main()
