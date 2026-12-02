
from pathlib import Path
from tempfile import TemporaryDirectory

from storage.json_exporter import JSONExporter


def test_export_posts():

    with TemporaryDirectory() as temp_dir:

        exporter = JSONExporter(temp_dir)

        posts = [
            {"post_id": "101", "post_type": "text"}
        ]

        output_file = exporter.export_posts(posts)

        assert output_file.exists()
        assert output_file.name == "posts.json"


def test_export_posts_and_reels_separately():

    with TemporaryDirectory() as temp_dir:

        exporter = JSONExporter(temp_dir)

        posts = [
            {"post_id": "101", "section": "post"}
        ]

        reels = [
            {"post_id": "202", "section": "reel"}
        ]

        posts_file = exporter.export_posts(
            posts,
            filename="posts.json"
        )

        reels_file = exporter.export_posts(
            reels,
            filename="reels.json"
        )

        assert posts_file.exists()
        assert reels_file.exists()
        assert posts_file != reels_file

        import json

        saved_posts = json.loads(
            posts_file.read_text(encoding="utf-8")
        )

        saved_reels = json.loads(
            reels_file.read_text(encoding="utf-8")
        )

        assert saved_posts[0]["section"] == "post"
        assert saved_reels[0]["section"] == "reel"


if __name__ == "__main__":
    test_export_posts()
    test_export_posts_and_reels_separately()
    print("JSON exporter tests passed!")
