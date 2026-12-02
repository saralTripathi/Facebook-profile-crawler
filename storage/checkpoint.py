
import json
from pathlib import Path
from datetime import datetime, timezone


class CheckpointManager:

    def __init__(self, checkpoint_dir):

        self.checkpoint_dir = Path(checkpoint_dir)

        self.checkpoint_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_checkpoint_path(self, profile_identifier):

        return (
            self.checkpoint_dir /
            f"{profile_identifier}_checkpoint.json"
        )

    def save(
        self,
        profile_identifier,
        profile_url,
        status,
        scroll_count=0,
        last_post_key=None,
        discovered_count=0,
        extracted_count=0
    ):

        checkpoint = {
            "profile_identifier": profile_identifier,
            "profile_url": profile_url,
            "crawl_status": status,
            "scroll_count": scroll_count,
            "last_post_key": last_post_key,
            "discovered_count": discovered_count,
            "extracted_count": extracted_count,
            "updated_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        path = self.get_checkpoint_path(
            profile_identifier
        )

        temp_path = path.with_suffix(".tmp")

        with open(temp_path, "w", encoding="utf-8") as file:

            json.dump(
                checkpoint,
                file,
                indent=4,
                ensure_ascii=False
            )

            file.flush()

        temp_path.replace(path)

        return checkpoint

    def load(self, profile_identifier):

        path = self.get_checkpoint_path(
            profile_identifier
        )

        if not path.exists():
            return None

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def delete(self, profile_identifier):

        path = self.get_checkpoint_path(
            profile_identifier
        )

        if path.exists():
            path.unlink()
            return True

        return False
