
from pathlib import Path
from tempfile import TemporaryDirectory

from storage.database import DatabaseManager


def test_database_storage():

    with TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "test.db"

        db = DatabaseManager(
            f"sqlite:///{db_path}"
        )

        post = {
            "post_id": "12345",
            "author": "Test Page",
            "post_type": "reel",
            "post_text": "Test video",
            "timestamp_text": "Today",
            "images": [],
            "videos": [{"duration_seconds": 30}],
            "engagement": {"reactions": 100},
            "extraction_status": "success"
        }

        db.save_post("TestProfile", post)

        # Saving the same post should update, not duplicate it.
        db.save_post("TestProfile", post)

        saved_posts = db.get_posts("TestProfile")

        assert len(saved_posts) == 1
        assert saved_posts[0]["post_id"] == "12345"
        assert saved_posts[0]["engagement"]["reactions"] == 100

        assert db.get_post_count("TestProfile") == 1

        db.close()


if __name__ == "__main__":
    test_database_storage()
    print("Database test passed!")
