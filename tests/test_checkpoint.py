
from tempfile import TemporaryDirectory

from storage.checkpoint import CheckpointManager


def test_checkpoint_save_and_load():

    with TemporaryDirectory() as temp_dir:

        manager = CheckpointManager(temp_dir)

        manager.save(
            profile_identifier="TinyTrouble3",
            profile_url="https://www.facebook.com/TinyTrouble3/",
            status="in_progress",
            scroll_count=10,
            last_post_key="id:12345",
            discovered_count=100,
            extracted_count=95
        )

        checkpoint = manager.load("TinyTrouble3")

        assert checkpoint["crawl_status"] == "in_progress"
        assert checkpoint["scroll_count"] == 10
        assert checkpoint["last_post_key"] == "id:12345"
        assert checkpoint["extracted_count"] == 95

def test_checkpoint_saves_resume_information():

    with TemporaryDirectory() as temp_dir:

        manager = CheckpointManager(temp_dir)

        manager.save(
            profile_identifier="TinyTrouble3",
            profile_url="https://www.facebook.com/TinyTrouble3/",
            status="in_progress",
            scroll_count=15,
            last_post_key="id:98765",
            discovered_count=150,
            extracted_count=145,
            last_scroll_top=12500,
            consecutive_empty_scrolls=1
        )

        checkpoint = manager.load("TinyTrouble3")

        assert checkpoint["scroll_count"] == 15
        assert checkpoint["last_scroll_top"] == 12500
        assert checkpoint["consecutive_empty_scrolls"] == 1
        assert checkpoint["last_post_key"] == "id:98765"


def test_checkpoint_delete():

    with TemporaryDirectory() as temp_dir:

        manager = CheckpointManager(temp_dir)

        manager.save(
            "TinyTrouble3",
            "https://www.facebook.com/TinyTrouble3/",
            "completed"
        )

        assert manager.delete("TinyTrouble3") is True
        assert manager.load("TinyTrouble3") is None


if __name__ == "__main__":
    test_checkpoint_save_and_load()
    test_checkpoint_delete()

    print("Checkpoint tests passed!")
