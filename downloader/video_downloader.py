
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
    value = str(value or "unknown")
    return re.sub(r"[^a-zA-Z0-9_-]", "_", value)


def get_video_extension(content_type, url):
    if content_type:
        extension = mimetypes.guess_extension(
            content_type.split(";")[0].strip()
        )

        if extension:
            return extension

    extension = Path(urlparse(url).path).suffix.lower()

    if extension in (".mp4", ".mov", ".webm", ".m4v"):
        return extension

    return ".mp4"


def download_video(url, destination, ssl_context):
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

        extension = get_video_extension(content_type, url)
        destination = destination.with_suffix(extension)
        destination.parent.mkdir(parents=True, exist_ok=True)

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


def get_selected_video_url(reel):
    """
    Get only one URL for a Reel.

    Supports both the new extractor output and existing reels.json data.
    """

    selected_url = reel.get("selected_video_url")

    if selected_url:
        return selected_url

    videos = reel.get("videos", [])

    if isinstance(videos, list):
        for video in videos:
            if isinstance(video, dict) and video.get("url"):
                return video["url"]

    candidates = reel.get("direct_video_candidates", [])

    if isinstance(candidates, list):
        for candidate in candidates:
            if isinstance(candidate, dict) and candidate.get("url"):
                return candidate["url"]

    return None


def download_reel_videos(profile_dir, limit=None):
    """
    Download at most one direct video per Reel.

    Output:
        media/videos/<reel_id>/video.mp4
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

        if not isinstance(reel, dict):
            result["failed"] += 1
            processed += 1
            continue

        reel_id = safe_filename(
            reel.get("reel_id")
            or reel.get("id")
            or reel.get("post_id")
        )

        video_url = get_selected_video_url(reel)

        if not video_url:
            reel["download_status"] = "no_direct_url"
            result["no_video_url"] += 1
            processed += 1
            continue

        video_dir = (
            profile_dir / "media" / "videos" / reel_id
        )
        video_dir.mkdir(parents=True, exist_ok=True)

        # Reuse an existing valid video rather than downloading again.
        existing_files = [
            path for path in video_dir.glob("video.*")
            if path.is_file() and path.stat().st_size > 0
        ]

        if existing_files:
            existing_file = existing_files[0]

            reel["local_video_path"] = str(existing_file)
            reel["download_status"] = "downloaded"
            reel["downloaded_bytes"] = existing_file.stat().st_size

            result["skipped"] += 1
            processed += 1
            continue

        destination = video_dir / "video.mp4"

        result["attempted"] += 1
        processed += 1

        try:
            downloaded_path = download_video(
                video_url,
                destination,
                ssl_context,
            )

            reel["local_video_path"] = str(downloaded_path)
            reel["download_status"] = "downloaded"
            reel["downloaded_bytes"] = (
                downloaded_path.stat().st_size
            )
            reel.pop("download_error", None)

            result["downloaded"] += 1

            print(f"Downloaded video: {downloaded_path}")

            time.sleep(2)

        except Exception as error:
            reel["download_status"] = "failed"
            reel["download_error"] = str(error)

            result["failed"] += 1

            print(
                f"Video download failed for {reel_id}: {error}"
            )

    with reels_file.open("w", encoding="utf-8") as file:
        json.dump(
            reels,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return result
