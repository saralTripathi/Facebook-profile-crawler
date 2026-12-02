
import re
from urllib.parse import urlparse


class PostExtractor:

    def __init__(self, page):
        self.page = page

    def parse_count(self, value):
        """Convert a visible count into an integer."""

        if not value:
            return None

        value = value.strip().replace(",", "")

        match = re.search(
            r'(\d+(?:\.\d+)?)\s*([KMB])?',
            value,
            re.IGNORECASE
        )

        if not match:
            return None

        number = float(match.group(1))
        suffix = (match.group(2) or "").upper()

        multiplier = {
            "K": 1000,
            "M": 1000000,
            "B": 1000000000
        }.get(suffix, 1)

        return int(number * multiplier)

    def extract_engagement(self, lines):
        """Extract reactions, comments and shares."""

        reactions = None
        comments = None
        shares = None

        for i, line in enumerate(lines):

            # Example:
            # All reactions:
            # 259
            if "all reactions" in line.lower():

                same_line = re.search(
                    r'all reactions\s*:?\s*([\d,.]+[KMB]?)',
                    line,
                    re.IGNORECASE
                )

                if same_line:
                    reactions = self.parse_count(
                        same_line.group(1)
                    )

                elif i + 1 < len(lines):
                    reactions = self.parse_count(lines[i + 1])

            # Extract comments only when explicitly labelled
            comment_match = re.search(
                r'([\d,.]+[KMB]?)\s+comments?\b',
                line,
                re.IGNORECASE
            )

            if comment_match:
                comments = self.parse_count(
                    comment_match.group(1)
                )

            # Extract shares only when explicitly labelled
            share_match = re.search(
                r'([\d,.]+[KMB]?)\s+shares?\b',
                line,
                re.IGNORECASE
            )

            if share_match:
                shares = self.parse_count(
                    share_match.group(1)
                )

        return {
            "reactions": reactions,
            "comments": comments,
            "shares": shares
        }

    def extract_video_duration(self, video, post_text):
        """Extract video duration in seconds."""

        # First try the browser's video duration property
        try:
            duration = video.evaluate(
                "(element) => element.duration"
            )

            if duration is not None and duration > 0:
                return round(duration, 2)

        except Exception:
            pass

        # Fallback: extract visible duration such as 0:00 / 0:30
        match = re.search(
            r'\d{1,2}:\d{2}\s*/\s*(\d{1,2}:\d{2})',
            post_text
        )

        if match:
            minutes, seconds = map(
                int,
                match.group(1).split(":")
            )

            return minutes * 60 + seconds

        return None

    def extract_post(self, article):

        try:
            text = article.inner_text(timeout=5000).strip()
        except Exception:
            return None

        if not text:
            return None

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        author = lines[0] if lines else None

        # Extract permalink
        permalink = None

        links = article.locator("a[href]")

        for i in range(links.count()):

            href = links.nth(i).get_attribute("href")

            if not href:
                continue

            if "/reel/" in href or "/posts/" in href:

                if href.startswith("/"):
                    href = "https://www.facebook.com" + href

                permalink = href
                break

        # Extract post ID
        post_id = None

        if permalink:

            match = re.search(
                r"/(?:reel|posts)/(\d+)",
                urlparse(permalink).path
            )

            if match:
                post_id = match.group(1)

        # Extract images
        images = []

        image_elements = article.locator("img")

        for i in range(image_elements.count()):

            image = image_elements.nth(i)

            src = image.get_attribute("src")
            alt = image.get_attribute("alt") or ""

            if not src:
                continue

            if src.startswith("data:"):
                continue

            if "emoji.php" in src:
                continue

            if "scontent" in src or "fbcdn" in src:

                images.append({
                    "url": src,
                    "alt": alt,
                    "type": "image"
                })

        # Extract videos
        videos = []

        video_elements = article.locator("video")

        for i in range(video_elements.count()):

            video = video_elements.nth(i)

            duration = self.extract_video_duration(
                video,
                text
            )

            videos.append({

                "src": video.get_attribute("src"),

                "poster": video.get_attribute("poster"),

                "duration_seconds": duration,

                "type": "video"

            })

        # Extract timestamp
        timestamp_text = None

        for line in lines:

            if re.search(
                r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)",
                line,
                re.IGNORECASE
            ):
                timestamp_text = line
                break

        # Extract engagement
        engagement = self.extract_engagement(lines)

        engagement_raw = [
            line for line in lines
            if (
                "reaction" in line.lower()
                or re.search(r'\d+\s+comments?', line, re.IGNORECASE)
                or re.search(r'\d+\s+shares?', line, re.IGNORECASE)
            )
        ]

        # Determine post type
        post_type = (
            "video" if videos
            else "image" if images
            else "text"
        )

        if permalink and "/reel/" in permalink:
            post_type = "reel"

        return {

            "post_id": post_id,

            "author": author,

            "permalink": permalink,

            "post_type": post_type,

            "post_text": text,

            "timestamp_text": timestamp_text,

            "images": images,

            "videos": videos,

            "engagement": {

                "raw_text": engagement_raw,

                "reactions": engagement["reactions"],

                "comments": engagement["comments"],

                "shares": engagement["shares"]

            },

            "extraction_status": "success"

        }
