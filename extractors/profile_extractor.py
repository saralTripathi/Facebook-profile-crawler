
import re
from typing import Optional


class ProfileExtractor:

    def __init__(self, page):
        self.page = page

    def get_meta(self, selector: str) -> Optional[str]:
        """Extract metadata from the page."""

        try:
            element = self.page.locator(selector).first

            if element.count() > 0:
                return element.get_attribute("content")

        except Exception:
            pass

        return None

    def extract_followers(self, text):
        """Extract follower count."""

        if not text:
            return None

        match = re.search(
            r'([\d,]+)\s+followers?\b',
            text,
            re.IGNORECASE
        )

        if match:
            return int(match.group(1).replace(",", ""))

        return None

    def extract_talking_about(self, text):
        """Extract talking-about count."""

        if not text:
            return None

        match = re.search(
            r'([\d,]+)\s+talking about this',
            text,
            re.IGNORECASE
        )

        if match:
            return int(match.group(1).replace(",", ""))

        return None

    def extract_profile(self):

        # Extract Open Graph metadata
        og_title = self.get_meta(
            'meta[property="og:title"]'
        )

        og_description = self.get_meta(
            'meta[property="og:description"]'
        )

        og_image = self.get_meta(
            'meta[property="og:image"]'
        )

        canonical_url = self.get_meta(
            'meta[property="og:url"]'
        )

        # Extract page title
        try:
            page_title = self.page.title()
        except Exception:
            page_title = None

        # Extract visible page text
        try:
            visible_text = self.page.locator("body").inner_text(
                timeout=10000
            )
        except Exception:
            visible_text = ""

        # Prefer Open Graph description for page statistics
        source_text = og_description or visible_text

        followers = self.extract_followers(source_text)

        talking_about = self.extract_talking_about(source_text)

        # Construct profile data
        profile_data = {

            "name": og_title or page_title,

            "profile_url": canonical_url or self.page.url,

            "bio": og_description,

            "profile_photo": og_image,

            "cover_photo": None,

            "about": {},

            "followers": followers,

            "talking_about": talking_about,

            "friends": None,

            "page_title": page_title,

            "metadata": {
                "og_title": og_title,
                "og_description": og_description,
                "og_image": og_image,
                "og_url": canonical_url
            },

            "visible_content_available": bool(
                visible_text.strip()
            )

        }

        return profile_data
