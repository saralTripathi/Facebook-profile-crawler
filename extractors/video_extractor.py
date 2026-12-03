
from urllib.parse import urlsplit


class VideoExtractor:
    """Capture publicly accessible video URLs from a rendered Reel page."""

    DIRECT_TYPES = {"mp4", "webm", "other_video"}
    STREAM_TYPES = {"hls_manifest", "dash_manifest"}

    def __init__(self, page):
        self.page = page
        self.network_media = []
        self._seen_urls = set()
        self._response_handler = self._capture_response

        # Register before navigating to the Reel.
        self.page.on("response", self._response_handler)

    @staticmethod
    def is_http_url(url):
        if not url:
            return False

        try:
            return urlsplit(url).scheme.lower() in ("http", "https")
        except (TypeError, ValueError):
            return False

    @staticmethod
    def classify_media(url, content_type=""):
        try:
            path = urlsplit(url).path.lower()
        except (TypeError, ValueError):
            return None

        content_type = (
            (content_type or "")
            .lower()
            .split(";")[0]
            .strip()
        )

        if (
            "video/mp4" in content_type
            or path.endswith((".mp4", ".m4v", ".mov"))
        ):
            return "mp4"

        if "video/webm" in content_type or path.endswith(".webm"):
            return "webm"

        if "mpegurl" in content_type or path.endswith(".m3u8"):
            return "hls_manifest"

        if "dash+xml" in content_type or path.endswith(".mpd"):
            return "dash_manifest"

        if content_type.startswith("video/"):
            return "other_video"

        return None

    def _capture_response(self, response):
        try:
            if response.status not in (200, 206):
                return

            url = response.url

            if not self.is_http_url(url):
                return

            headers = response.headers
            content_type = headers.get("content-type", "")
            media_type = self.classify_media(url, content_type)

            if not media_type or url in self._seen_urls:
                return

            self._seen_urls.add(url)

            self.network_media.append({
                "url": url,
                "media_type": media_type,
                "content_type": (
                    content_type.split(";")[0].strip().lower()
                ),
                "status_code": response.status,
            })

            print(
                f"[VIDEO NETWORK] {media_type} | "
                f"HTTP {response.status} | {url[:160]}"
            )

        except Exception as error:
            print("[VIDEO NETWORK ERROR]:", error)

    def extract(self):
        dom_videos = self.page.locator("video").evaluate_all("""
            elements => elements.map(video => ({
                current_src: video.currentSrc || null,
                src: video.getAttribute('src'),
                poster: video.poster || null,
                duration: Number.isFinite(video.duration)
                    ? video.duration : null,
                ready_state: video.readyState,
                network_state: video.networkState,
                sources: Array.from(
                    video.querySelectorAll('source')
                ).map(source => source.src).filter(Boolean)
            }))
        """)

        dom_video_details = []
        dom_candidates = []

        for item in dom_videos:
            raw_urls = (
                [item.get("current_src"), item.get("src")]
                + item.get("sources", [])
            )

            candidates = []

            for url in raw_urls:
                if self.is_http_url(url) and url not in candidates:
                    candidates.append(url)

            dom_video_details.append({
                "source_candidates": candidates,
                "poster": item.get("poster"),
                "duration_seconds": item.get("duration"),
                "ready_state": item.get("ready_state"),
                "network_state": item.get("network_state"),
                "type": "video",
            })

            dom_candidates.extend(candidates)

        # Collect direct video URLs from DOM and network responses.
        all_candidates = []

        for url in dom_candidates:
            all_candidates.append({
                "url": url,
                "media_type": "dom_source",
            })

        for media in self.network_media:
            if media["media_type"] in self.DIRECT_TYPES:
                all_candidates.append({
                    "url": media["url"],
                    "media_type": media["media_type"],
                })

        # Exact URL deduplication.
        unique_candidates = []
        seen = set()

        for candidate in all_candidates:
            url = candidate["url"]

            if url not in seen:
                seen.add(url)
                unique_candidates.append(candidate)

        # Prefer a direct MP4 URL. Otherwise use the first available
        # direct video URL. We do not assume URL tokens indicate quality.
        mp4_candidates = [
            item for item in unique_candidates
            if item["media_type"] in ("mp4", "dom_source")
            and self.classify_media(item["url"]) == "mp4"
        ]

        selected_candidate = (
            mp4_candidates[0]
            if mp4_candidates
            else (
                unique_candidates[0]
                if unique_candidates
                else None
            )
        )

        manifests = [
            item for item in self.network_media
            if item["media_type"] in self.STREAM_TYPES
        ]

        if selected_candidate:
            status = "video_url_extracted"
        elif manifests:
            status = "streaming_manifest_detected"
        elif not dom_videos:
            status = "no_video_element"
        else:
            status = "video_element_without_direct_url"

        # IMPORTANT: videos contains at most ONE downloadable URL.
        selected_videos = (
            [{
                "url": selected_candidate["url"],
                "media_type": selected_candidate["media_type"],
            }]
            if selected_candidate
            else []
        )

        return {
            "videos": selected_videos,
            "selected_video_url": (
                selected_candidate["url"]
                if selected_candidate else None
            ),
            "direct_video_candidates": unique_candidates,
            "network_media_candidates": self.network_media,
            "dom_video_details": dom_video_details,
            "video_extraction_status": status,
        }

    def close(self):
        """Remove the response listener."""
        try:
            self.page.remove_listener(
                "response",
                self._response_handler
            )
        except Exception:
            pass
