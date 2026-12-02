
import json
from pathlib import Path


class JSONExporter:

    def __init__(self, output_dir):

        self.output_dir = Path(output_dir)

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def export_posts(self, posts, filename="posts.json"):

        output_file = self.output_dir / filename

        temp_file = output_file.with_suffix(".tmp")

        with open(temp_file, "w", encoding="utf-8") as file:

            json.dump(
                posts,
                file,
                indent=4,
                ensure_ascii=False
            )

            file.flush()

        temp_file.replace(output_file)

        print("Posts exported:", len(posts))
        print("Export location:", output_file)

        return output_file

    def export_report(self, report, filename="crawl_report.json"):

        output_file = self.output_dir / filename

        temp_file = output_file.with_suffix(".tmp")

        with open(temp_file, "w", encoding="utf-8") as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

            file.flush()

        temp_file.replace(output_file)

        print("Crawl report exported:", output_file)

        return output_file
