
import re
from urllib.parse import urljoin, urlsplit


class ReelGridExtractor:
    """
    Extracts publicly rendered Reel cards from a Facebook profile.

    This extracts visible grid metadata only. It does not claim
    to retrieve the underlying video file or full Reel metadata.
    """

    REEL_SELECTOR = 'a[aria-label="Reel tile preview"]'

    def __init__(self, page):
        self.page = page

    @staticmethod
    def extract_reel_id(url):
        match = re.search(r"/reel/(\d+)", url or "")

        return match.group(1) if match else None

    @staticmethod
    def normalize_count(value):
        if not value:
            return None

        value = value.strip().replace(",", "").upper()

        match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*([KMB]?)",
            value
        )

        if not match:
            return None

        number = float(match.group(1))
        suffix = match.group(2)

        multiplier = {
            "": 1,
            "K": 1000,
            "M": 1000000,
            "B": 1000000000
        }[suffix]

        return int(number * multiplier)

    def extract(self):
        results = []
        seen_ids = set()

        cards = self.page.locator(self.REEL_SELECTOR)

        print("Visible Reel cards:", cards.count())

        for index in range(cards.count()):
            card = cards.nth(index)

            try:
                href = card.get_attribute("href")

                if not href:
                    continue

                reel_url = urljoin(
                    "https://www.facebook.com/",
                    href
                )

                reel_id = self.extract_reel_id(reel_url)

                if not reel_id or reel_id in seen_ids:
                    continue

                seen_ids.add(reel_id)

                image = card.locator("img").first

                thumbnail_url = None

                if image.count():
                    thumbnail_url = image.get_attribute("src")

                visible_text = card.inner_text(
                    timeout=3000
                ).strip()

                reel = {
                    "post_id": reel_id,
                    "permalink": reel_url,
                    "post_type": "reel",
                    "author": None,
                    "post_text": None,
                    "timestamp_text": None,
                    "images": (
                        [{"url": thumbnail_url}]
                        if thumbnail_url else []
                    ),
                    "videos": [],
                    "engagement": {},
                    "grid_metadata": {
                        "visible_count_text": visible_text or None,
                        "visible_count_value": (
                            self.normalize_count(visible_text)
                        ),
                        "count_type": "unverified_grid_metric"
                    },
                    "extraction_status": "grid_metadata_only"
                }

                results.append(reel)

                print(
                    f"Reel {len(results)}: "
                    f"{reel_id} | {visible_text}"
                )

            except Exception as error:
                print(
                    f"Reel card {index + 1} extraction failed:",
                    error
                )

        return results
