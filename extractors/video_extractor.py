
from urllib.parse import urlsplit


class VideoExtractor:
    """
    Extract video information from the currently opened Reel page.

    Only captures media URLs exposed by the rendered page.
    Does not attempt to bypass access restrictions.
    """

    def __init__(self, page):
        self.page = page

    @staticmethod
    def is_http_url(url):
        if not url:
            return False

        return urlsplit(url).scheme in ("http", "https")

    def extract(self):
        videos = self.page.locator("video").evaluate_all("""
            elements => elements.map(video => ({
                current_src: video.currentSrc || null,
                src: video.getAttribute("src"),
                poster: video.poster || null,
                duration: Number.isFinite(video.duration)
                    ? video.duration : null,
                ready_state: video.readyState,
                network_state: video.networkState,
                sources: Array.from(video.querySelectorAll("source"))
                    .map(source => source.src)
                    .filter(Boolean)
            }))
        """)

        results = []

        for video in videos:
            candidates = []

            for url in (
                [video.get("current_src"), video.get("src")]
                + video.get("sources", [])
            ):
                if self.is_http_url(url) and url not in candidates:
                    candidates.append(url)

            # A blob URL is not a directly downloadable media URL.
            has_blob_source = any(
                str(url or "").startswith("blob:")
                for url in (
                    [video.get("current_src"), video.get("src")]
                    + video.get("sources", [])
                )
            )

            results.append({
                "src": candidates[0] if candidates else None,
                "source_candidates": candidates,
                "poster": video.get("poster"),
                "duration_seconds": video.get("duration"),
                "ready_state": video.get("ready_state"),
                "network_state": video.get("network_state"),
                "blob_source_detected": has_blob_source,
                "type": "video"
            })

        if not results:
            status = "no_video_element"
        elif any(item["src"] for item in results):
            status = "video_url_extracted"
        elif any(item["blob_source_detected"] for item in results):
            status = "blob_source_not_directly_downloadable"
        else:
            status = "video_element_without_direct_url"

        return {
            "videos": results,
            "video_extraction_status": status
        }
