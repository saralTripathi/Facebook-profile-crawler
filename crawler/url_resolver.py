
from urllib.parse import urlparse, parse_qs
from dataclasses import dataclass
from typing import Optional


@dataclass
class ResolvedURL:
    original_url: str
    url_type: str
    profile_id: Optional[str] = None
    username: Optional[str] = None
    video_id: Optional[str] = None


class FacebookURLResolver:

    ALLOWED_DOMAINS = {
        "facebook.com",
        "www.facebook.com",
        "m.facebook.com",
        "fb.watch"
    }

    VIDEO_PATHS = {
        "/reel/",
        "/watch",
        "/videos/",
        "/share/v/"
    }

    def resolve(self, url: str) -> ResolvedURL:

        if not url.startswith(("https://", "http://")):
            url = "https://" + url

        parsed = urlparse(url)

        domain = (parsed.hostname or "").lower()

        if domain not in self.ALLOWED_DOMAINS:
            raise ValueError("Unsupported Facebook URL")

        path = parsed.path
        query = parse_qs(parsed.query)

        # Case 1: Numeric profile ID
        if path.rstrip("/") == "/profile.php":

            profile_id = query.get("id", [None])[0]

            if not profile_id:
                raise ValueError("Profile ID is missing")

            return ResolvedURL(
                original_url=url,
                url_type="profile",
                profile_id=profile_id
            )

        # Case 2: Video URL
        is_video = (
            any(path.startswith(p) for p in self.VIDEO_PATHS)
            or (path == "/watch" and "v" in query)
            or domain == "fb.watch"
        )

        if is_video:

            video_id = query.get("v", [None])[0]

            if not video_id:
                video_id = path.rstrip("/").split("/")[-1]

            return ResolvedURL(
                original_url=url,
                url_type="video",
                video_id=video_id
            )

        # Case 3: Profile URL
        parts = [p for p in path.split("/") if p]

        if not parts:
            raise ValueError("Could not identify Facebook profile")

        # First path component is usually the username
        username = parts[0]

        return ResolvedURL(
            original_url=url,
            url_type="profile",
            username=username
        )


if __name__ == "__main__":

    resolver = FacebookURLResolver()

    test_urls = [
        "https://www.facebook.com/TinyTrouble3/reels/",
        "https://www.facebook.com/profile.php?id=61596767847159&sk=reels_tab",
        "https://www.facebook.com/reel/123456789",
        "https://www.facebook.com/watch/?v=987654321"
    ]

    for url in test_urls:

        result = resolver.resolve(url)

        print("\nOriginal URL:", result.original_url)
        print("Type:", result.url_type)
        print("Username:", result.username)
        print("Profile ID:", result.profile_id)
        print("Video ID:", result.video_id)
