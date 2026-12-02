
import re
from typing import Optional, Dict, Any, List


class ProfileExtractor:
    """Extract publicly visible Facebook profile information."""

    EMAIL_PATTERN = re.compile(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        re.IGNORECASE
    )

    def __init__(self, page):
        self.page = page

    def get_meta(self, selector: str) -> Optional[str]:
        try:
            element = self.page.locator(selector).first

            if element.count() > 0:
                return element.get_attribute("content")
        except Exception:
            pass

        return None

    @staticmethod
    def parse_count(value: Optional[str]) -> Optional[int]:
        if not value:
            return None

        match = re.search(
            r"([\d,.]+)\s*([KMB])?",
            str(value),
            re.IGNORECASE
        )

        if not match:
            return None

        try:
            number = float(match.group(1).replace(",", ""))
            suffix = (match.group(2) or "").upper()

            multipliers = {
                "K": 1_000,
                "M": 1_000_000,
                "B": 1_000_000_000
            }

            return int(number * multipliers.get(suffix, 1))
        except (ValueError, TypeError):
            return None

    def extract_count_by_label(
        self,
        text: str,
        label_pattern: str
    ) -> Optional[int]:

        if not text:
            return None

        match = re.search(
            rf"([\d,.]+\s*[KMB]?)\s*{label_pattern}\b",
            text,
            re.IGNORECASE
        )

        return self.parse_count(match.group(1)) if match else None

    def extract_followers(self, text):
        return self.extract_count_by_label(text, r"followers?")

    def extract_following(self, text):
        return self.extract_count_by_label(text, r"following")

    def extract_talking_about(self, text):
        return self.extract_count_by_label(text, r"talking about this")

    def extract_email(self, text) -> Optional[str]:
        if not text:
            return None

        match = self.EMAIL_PATTERN.search(text)
        return match.group(0) if match else None

    @staticmethod
    def extract_category(text) -> Optional[str]:
        if not text:
            return None

        match = re.search(
            r"Page\s*[·•]\s*([^\n]+)",
            text,
            re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

        lines = [line.strip() for line in text.splitlines() if line.strip()]

        for index, line in enumerate(lines):
            if line.lower() == "categories" and index + 1 < len(lines):
                return lines[index + 1]

        return None

   
    @staticmethod
    def extract_languages(text) -> List[str]:
        if not text:
            return []

        lines = [line.strip() for line in text.splitlines()]

        languages = []

        for index, line in enumerate(lines):
            match = re.fullmatch(
                r"([A-Za-z][A-Za-z -]{0,40}?)\s+language",
                line,
                re.IGNORECASE
            )

            if match:
                language = match.group(1).strip()

                if language.lower() not in {
                    "email address",
                    "phone number"
                }:
                    languages.append(language)

        return list(dict.fromkeys(languages))


    @staticmethod
    def extract_bio(description: Optional[str]) -> Optional[str]:
        """Remove the observed name and audience-statistics prefix."""

        if not description:
            return None

        bio = re.sub(
            r"^.*?\bfollowers?\b"
            r"(?:\s*[·•]\s*[\d,.]+\s*[KMB]?\s*talking about this\b)?"
            r"[.·•]?\s*",
            "",
            description,
            count=1,
            flags=re.IGNORECASE | re.DOTALL
        )

        bio = bio.strip()

        return bio or None

    def get_visible_text(self) -> str:
        try:
            return self.page.locator("body").inner_text(timeout=10000)
        except Exception:
            return ""

    def extract_about_details(self, text: Optional[str] = None) -> Dict[str, Any]:
        if text is None:
            text = self.get_visible_text()

        return {
            "email": self.extract_email(text),
            "category": self.extract_category(text),
            "languages": self.extract_languages(text),
            "raw_text": text if text.strip() else None
        }

    def extract_profile(self) -> Dict[str, Any]:
        og_title = self.get_meta('meta[property="og:title"]')
        og_description = self.get_meta('meta[property="og:description"]')
        og_image = self.get_meta('meta[property="og:image"]')
        canonical_url = self.get_meta('meta[property="og:url"]')

        try:
            page_title = self.page.title()
        except Exception:
            page_title = None

        visible_text = self.get_visible_text()

        source_text = "\n".join(
            value for value in [og_description, visible_text] if value
        )

        about_details = self.extract_about_details(visible_text)

        return {
            "name": og_title or page_title,
            "profile_url": canonical_url or self.page.url,
            "bio": self.extract_bio(og_description),

            "profile_photo": og_image,
            "profile_photo_source": "og:image" if og_image else None,
            "cover_photo": None,

            "about": about_details,

            "followers": self.extract_followers(source_text),
            "following": self.extract_following(source_text),
            "talking_about": self.extract_talking_about(source_text),
            "friends": None,

            "category": about_details["category"],
            "contact_info": {
                "email": about_details["email"]
            },

            "page_title": page_title,

            "metadata": {
                "og_title": og_title,
                "og_description": og_description,
                "og_image": og_image,
                "og_url": canonical_url
            },

            "visible_content_available": bool(visible_text.strip()),

            "extraction_status": {
                "profile": "extracted" if og_title or visible_text else "unavailable",
                "about": (
                    "partially_extracted"
                    if about_details["email"]
                    or about_details["category"]
                    or about_details["languages"]
                    else "not_verified"
                )
            }
        }
