
from pathlib import Path
from tempfile import TemporaryDirectory

from storage.database import DatabaseManager


def test_batch_saving():

    with TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "batch_test.db"

        db = DatabaseManager(f"sqlite:///{db_path}")

        posts = [
            {
                "post_id": "101",
                "post_text": "First Reel",
                "engagement": {"reactions": 100}
            },
            {
                "post_id": "102",
                "post_text": "Second Reel",
                "engagement": {"reactions": 200}
            }
        ]

        db.save_posts("TestProfile", posts)

        # Save the same records again.
        db.save_posts("TestProfile", posts)

        saved = db.get_posts("TestProfile")

        assert len(saved) == 2
        assert db.get_post_count("TestProfile") == 2

        db.close()


if __name__ == "__main__":
    test_batch_saving()
    print("Batch database test passed!")
