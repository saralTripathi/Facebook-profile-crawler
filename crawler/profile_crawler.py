
import json
import re

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs

from extractors.profile_extractor import ProfileExtractor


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
                f"https://www.facebook.com/profile.php?id={identifier}"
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

            current_url = self.page.url.lower()

            if "/login" in current_url:
                raise RuntimeError(
                    "Facebook requires login. Crawl stopped."
                )

            if "/checkpoint" in current_url:
                raise RuntimeError(
                    "Facebook checkpoint encountered. Crawl stopped."
                )

            extractor = ProfileExtractor(self.page)

            profile_data = extractor.extract_profile()

            if not profile_data:
                raise RuntimeError(
                    "Profile metadata could not be extracted."
                )

            profile_data["profile_url"] = normalized_url

            profile_data["crawl_status"] = "metadata_collected"

            profile_data["crawled_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            identifier = self.get_profile_identifier(
                normalized_url
            )

            profile_dir = self.output_dir / identifier

            profile_dir.mkdir(
                parents=True,
                exist_ok=True
            )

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

            print("\nProfile extraction successful!")
            print("Profile name:", profile_data.get("name"))
            print("Profile URL:", normalized_url)
            print("Saved to:", output_file)

            return profile_data

        except Exception as error:

            print("\nProfile crawling failed:", error)

            return None
