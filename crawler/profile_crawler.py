
import json
import re

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs, urlencode

from config import DATABASE_URL
from extractors.profile_extractor import ProfileExtractor
from storage.database import DatabaseManager


class ProfileCrawler:

    def __init__(self, page, output_dir):

        self.page = page
        self.output_dir = Path(output_dir)

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def normalize_profile_url(self, profile_url):

        parsed = urlparse(profile_url)
        query = parse_qs(parsed.query)

        if "id" in query:
            identifier = query["id"][0]

            return (
                f"https://www.facebook.com/profile.php?"
                f"{urlencode({'id': identifier})}"
            )

        parts = [
            part for part in parsed.path.split("/")
            if part
        ]

        if not parts:
            raise ValueError("Could not identify Facebook profile.")

        return f"https://www.facebook.com/{parts[0]}/"

    def get_profile_identifier(self, profile_url):

        parsed = urlparse(profile_url)
        query = parse_qs(parsed.query)

        if "id" in query:
            identifier = query["id"][0]
        else:
            parts = [
                part for part in parsed.path.split("/")
                if part
            ]

            identifier = parts[0] if parts else "unknown_profile"

        return re.sub(
            r"[^a-zA-Z0-9_-]",
            "_",
            identifier
        )

    def is_restricted_page(self):

        current_url = self.page.url.lower()

        if "/login" in current_url:
            raise RuntimeError(
                "Facebook requires login. Crawl stopped."
            )

        if "/checkpoint" in current_url:
            raise RuntimeError(
                "Facebook checkpoint encountered. Crawl stopped."
            )

    def extract_about_page(self, normalized_url):

        parsed = urlparse(normalized_url)

        if "id" in parse_qs(parsed.query):
            about_url = normalized_url + "&sk=about"
        else:
            about_url = normalized_url.rstrip("/") + "/about"

        print("\nOpening About page:", about_url)

        try:

            response = self.page.goto(
                about_url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if response and response.status >= 400:
                raise RuntimeError(
                    f"About page returned HTTP {response.status}"
                )

            self.page.wait_for_timeout(5000)
            self.is_restricted_page()

            extractor = ProfileExtractor(self.page)
            about_text = extractor.get_visible_text()

            if not about_text.strip():
                raise RuntimeError(
                    "No visible About-page content."
                )

            about_details = extractor.extract_about_details(
                about_text
            )

            print("About-page extraction completed.")

            return about_details

        except Exception as error:

            print("About-page extraction incomplete:", error)

            return {
                "email": None,
                "category": None,
                "languages": [],
                "raw_text": None,
                "extraction_error": str(error)
            }

    def crawl(self, profile_url):

        try:

            normalized_url = self.normalize_profile_url(
                profile_url
            )

            print(
                f"\nStarting profile crawl: {normalized_url}"
            )

            response = self.page.goto(
                normalized_url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if response and response.status >= 400:
                raise RuntimeError(
                    f"Page returned HTTP {response.status}"
                )

            self.page.wait_for_timeout(3000)
            self.is_restricted_page()

            extractor = ProfileExtractor(self.page)
            profile_data = extractor.extract_profile()

            if not profile_data:
                raise RuntimeError(
                    "Profile metadata could not be extracted."
                )

            profile_data["profile_url"] = normalized_url

            # Collect publicly visible About information.
            about_details = self.extract_about_page(
                normalized_url
            )

            existing_about = profile_data.get("about") or {}

            existing_about.update({
                "email": about_details.get("email"),
                "category": (
                    about_details.get("category")
                    or existing_about.get("category")
                ),
                "languages": about_details.get("languages", []),
                "raw_text": about_details.get("raw_text"),
                "extraction_error": about_details.get(
                    "extraction_error"
                )
            })

            profile_data["about"] = existing_about

            profile_data["category"] = (
                about_details.get("category")
                or profile_data.get("category")
            )

            profile_data["contact_info"] = {
                "email": about_details.get("email")
            }

            profile_data["crawl_status"] = (
                "profile_and_about_collected"
                if about_details.get("raw_text")
                else "profile_collected_about_incomplete"
            )

            profile_data["crawled_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            identifier = self.get_profile_identifier(
                normalized_url
            )

            # Save profile JSON.
            profile_dir = self.output_dir / identifier
            profile_dir.mkdir(parents=True, exist_ok=True)

            output_file = profile_dir / "profile.json"

            with open(
                output_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    profile_data,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            print("Profile JSON saved:", output_file)

            # Save the same profile information in SQLite.
            database = DatabaseManager(DATABASE_URL)

            try:
                database.save_profile(
                    identifier,
                    profile_data
                )

                print("Profile saved to SQLite successfully.")

            finally:
                database.close()

            print("\nProfile extraction completed!")
            print("Profile name:", profile_data.get("name"))
            print("Followers:", profile_data.get("followers"))
            print("Following:", profile_data.get("following"))
            print(
                "Email:",
                profile_data.get("contact_info", {}).get("email")
            )
            print("Category:", profile_data.get("category"))
            print(
                "Languages:",
                profile_data.get("about", {}).get("languages")
            )
            print("Crawl status:", profile_data.get("crawl_status"))

            return profile_data

        except Exception as error:

            print("\nProfile crawling failed:", error)

            return None
