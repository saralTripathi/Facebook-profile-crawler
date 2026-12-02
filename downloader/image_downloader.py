
import argparse
import json
import mimetypes
import re
import ssl
import time
import urllib.error
import urllib.request

from pathlib import Path
from urllib.parse import urlparse

import certifi


def safe_filename(value):
    """Convert an identifier into a filesystem-safe name."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(value))


def get_image_extension(content_type, url):
    """Determine the image extension from its response or URL."""
    extension = mimetypes.guess_extension(
        content_type.split(";")[0].strip()
    )

    if extension:
        return ".jpg" if extension == ".jpe" else extension

    url_extension = Path(urlparse(url).path).suffix.lower()

    if url_extension in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        return url_extension

    return ".jpg"


def download_image(url, destination, ssl_context):
    """Download and validate one image."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(
        request,
        context=ssl_context,
        timeout=30
    ) as response:

        if response.status != 200:
            raise RuntimeError(
                f"Unexpected HTTP status: {response.status}"
            )

        content_type = response.headers.get("Content-Type", "")

        if not content_type.lower().startswith("image/"):
            raise RuntimeError(
                f"Unexpected content type: {content_type}"
            )

        image_data = response.read()

        if not image_data:
            raise RuntimeError("Downloaded image is empty")

        extension = get_image_extension(content_type, url)
        final_path = destination.with_suffix(extension)

        final_path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path = final_path.with_name(
            final_path.name + ".tmp"
        )

        try:
            temporary_path.write_bytes(image_data)
            temporary_path.replace(final_path)
        finally:
            if temporary_path.exists():
                temporary_path.unlink()

        return final_path, len(image_data)


def download_reel_images(profile_dir, limit=None):
    """
    Download images referenced in a profile's reels.json.

    The JSON records are updated with local paths and download status.
    """
    profile_dir = Path(profile_dir)
    json_path = profile_dir / "reels.json"

    if not json_path.exists():
        raise FileNotFoundError(f"Missing file: {json_path}")

    records = json.loads(json_path.read_text(encoding="utf-8"))

    if not isinstance(records, list):
        raise ValueError("Expected reels.json to contain a JSON list")

    ssl_context = ssl.create_default_context(
        cafile=certifi.where()
    )

    attempted = 0
    downloaded = 0
    failed = 0
    skipped = 0

    for record in records:
        reel_id = safe_filename(
            record.get("post_id") or "unknown_reel"
        )

        images = record.get("images", [])

        for image_index, image in enumerate(images, start=1):

            if not isinstance(image, dict):
                continue

            image_url = image.get("url")

            if not image_url:
                continue

            if limit is not None and attempted >= limit:
                break

            attempted += 1

            reel_dir = (
                profile_dir
                / "media"
                / "reels"
                / reel_id
            )

            # Reuse an existing downloaded file if present.
            existing_path = image.get("local_path")

            if existing_path:
                existing_file = profile_dir / existing_path

                if existing_file.is_file() and existing_file.stat().st_size > 0:
                    image["download_status"] = "downloaded"
                    skipped += 1
                    continue

            try:
                destination = reel_dir / f"image_{image_index:03d}"

                final_path, file_size = download_image(
                    image_url,
                    destination,
                    ssl_context
                )

                image["local_path"] = str(
                    final_path.relative_to(profile_dir)
                )
                image["download_status"] = "downloaded"
                image["downloaded_bytes"] = file_size
                image.pop("download_error", None)

                downloaded += 1

                print(
                    f"[SUCCESS] Reel {reel_id}: "
                    f"{image['local_path']} ({file_size} bytes)"
                )

            except (
                urllib.error.URLError,
                TimeoutError,
                OSError,
                RuntimeError,
                ValueError
            ) as error:

                image["download_status"] = "failed"
                image["download_error"] = str(error)[:300]

                failed += 1

                print(
                    f"[FAILED] Reel {reel_id}, "
                    f"image {image_index}: {error}"
                )

            # Small pause between requests.
            time.sleep(0.3)

        if limit is not None and attempted >= limit:
            break

    # Save updated metadata atomically.
    temporary_json = json_path.with_suffix(".json.tmp")

    temporary_json.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary_json.replace(json_path)

    print("\n========== IMAGE DOWNLOAD SUMMARY ==========")
    print("Images attempted:", attempted)
    print("Successfully downloaded:", downloaded)
    print("Failed:", failed)
    print("Already available:", skipped)
    print("Metadata updated:", json_path)
    print("============================================")

    return {
        "attempted": attempted,
        "downloaded": downloaded,
        "failed": failed,
        "skipped": skipped,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Download images from a profile's Reels metadata"
    )

    parser.add_argument(
        "--profile-dir",
        required=True,
        help="Path to the profile output directory"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of images to attempt"
    )

    args = parser.parse_args()

    download_reel_images(
        profile_dir=args.profile_dir,
        limit=args.limit
    )
