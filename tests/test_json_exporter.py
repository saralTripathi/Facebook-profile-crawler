
import json
from tempfile import TemporaryDirectory

from storage.json_exporter import JSONExporter


def test_export_posts():

    with TemporaryDirectory() as temp_dir:

        exporter = JSONExporter(temp_dir)

        posts = [
            {
                "post_id": "123",
                "post_text": "Test Reel"
            }
        ]

        output_file = exporter.export_posts(posts)

        assert output_file.exists()

        with open(output_file, encoding="utf-8") as file:
            saved_data = json.load(file)

        assert len(saved_data) == 1
        assert saved_data[0]["post_id"] == "123"


def test_export_report():

    with TemporaryDirectory() as temp_dir:

        exporter = JSONExporter(temp_dir)

        report = {
            "total_posts": 100,
            "successful": 95,
            "failed": 5
        }

        output_file = exporter.export_report(report)

        assert output_file.exists()

        with open(output_file, encoding="utf-8") as file:
            saved_data = json.load(file)

        assert saved_data["total_posts"] == 100


if __name__ == "__main__":
    test_export_posts()
    test_export_report()
    print("JSON exporter tests passed!")
