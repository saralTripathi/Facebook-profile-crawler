
import json
import mimetypes
import re
import ssl
import tempfile
import time

from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import certifi


def safe_filename(value):
    """Convert an ID into a filesystem-safe filename."""
    value = str(value or "unknown")
    return re.sub(r"[^a-zA-Z0-9_-]", "_", value)


def get_video_extension(content_type, url):
    """Determine the video file extension."""
    if content_type:
        extension = mimetypes.guess_extension(
            content_type.split(";")[0].strip()
        )

        if extension:
            return extension

    path = urlparse(url).path
    extension = Path(path).suffix.lower()

    if extension in (".mp4", ".mov", ".webm", ".m4v"):
        return extension

    return ".mp4"


def download_video(url, destination, ssl_context):
    """Download an accessible direct video URL safely."""

    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "video/*,*/*;q=0.8",
        },
    )

    with urlopen(
        request,
        timeout=60,
        context=ssl_context,
    ) as response:

        if response.status != 200:
            raise RuntimeError(
                f"Unexpected HTTP status: {response.status}"
            )

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        if not content_type.startswith("video/"):
            raise RuntimeError(
                f"URL did not return video content: {content_type}"
            )

        extension = get_video_extension(
            content_type,
            url,
        )

        destination = destination.with_suffix(extension)
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                dir=destination.parent,
                suffix=".part",
            ) as temporary_file:

                temporary_path = Path(temporary_file.name)

                while True:
                    chunk = response.read(1024 * 1024)

                    if not chunk:
                        break

                    temporary_file.write(chunk)

            if temporary_path.stat().st_size == 0:
                raise RuntimeError("Downloaded video is empty.")

            temporary_path.replace(destination)

        except Exception:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()

            raise

    return destination


def download_reel_videos(profile_dir, limit=None):
    """
    Download videos only when reels.json contains direct video URLs.

    Expected structure:
    {
        "reel_id": "...",
        "videos": [
            {
                "url": "https://example.com/video.mp4"
            }
        ]
    }
    """

    profile_dir = Path(profile_dir)
    reels_file = profile_dir / "reels.json"

    if not reels_file.exists():
        raise FileNotFoundError(
            f"Reels metadata not found: {reels_file}"
        )

    with reels_file.open("r", encoding="utf-8") as file:
        reels = json.load(file)

    if not isinstance(reels, list):
        raise ValueError(
            "Expected reels.json to contain a JSON list."
        )

    ssl_context = ssl.create_default_context(
        cafile=certifi.where()
    )

    result = {
        "attempted": 0,
        "downloaded": 0,
        "failed": 0,
        "skipped": 0,
        "no_video_url": 0,
    }

    processed = 0

    for reel in reels:

        if limit is not None and processed >= limit:
            break

        reel_id = safe_filename(
            reel.get("reel_id")
            or reel.get("id")
            or reel.get("post_id")
        )

        videos = reel.get("videos", [])

        if not isinstance(videos, list) or not videos:
            result["no_video_url"] += 1
            continue

        for video_index, video in enumerate(videos, start=1):

            if limit is not None and processed >= limit:
                break

            if not isinstance(video, dict):
                result["failed"] += 1
                continue

            video_url = video.get("url")

            if not video_url:
                video["download_status"] = "no_direct_url"
                result["no_video_url"] += 1
                continue

            destination = (
                profile_dir
                / "media"
                / "videos"
                / reel_id
                / f"video_{video_index}"
            )

            local_path = video.get("local_path")

            if local_path:
                existing_file = Path(local_path)

                if (
                    existing_file.exists()
                    and existing_file.stat().st_size > 0
                ):
                    video["download_status"] = "downloaded"
                    result["skipped"] += 1
                    processed += 1
                    continue

            result["attempted"] += 1
            processed += 1

            try:
                downloaded_path = download_video(
                    video_url,
                    destination,
                    ssl_context,
                )

                video["local_path"] = str(downloaded_path)
                video["download_status"] = "downloaded"
                video["downloaded_bytes"] = (
                    downloaded_path.stat().st_size
                )
                video.pop("download_error", None)

                result["downloaded"] += 1

                print(
                    f"Downloaded video: {downloaded_path}"
                )

                # Small delay between downloads.
                time.sleep(2)

            except Exception as error:
                video["download_status"] = "failed"
                video["download_error"] = str(error)

                result["failed"] += 1

                print(
                    f"Video download failed for {reel_id}: {error}"
                )

    # Save updated download information.
    with reels_file.open("w", encoding="utf-8") as file:
        json.dump(
            reels,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return result