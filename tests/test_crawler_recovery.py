
from unittest.mock import MagicMock

from crawler.post_crawler import PostCrawler


def make_crawler(tmp_path):
    page = MagicMock()
    crawler = PostCrawler(
        page=page,
        output_dir=tmp_path,
        database_url="sqlite:///:memory:"
    )
    crawler.configure_section("reels")
    crawler.profile_url = (
        "https://www.facebook.com/example/?sk=reels_tab"
    )
    return crawler


def test_resume_checkpoint_validates_profile_and_status(tmp_path):
    crawler = make_crawler(tmp_path)

    crawler.checkpoint_manager.save(
        profile_identifier=crawler.checkpoint_identifier,
        profile_url=crawler.profile_url,
        status="interrupted",
        scroll_count=5,
        last_post_key="id:123",
        discovered_count=20,
        extracted_count=20,
    )

    checkpoint = crawler.get_resume_checkpoint()

    assert checkpoint is not None
    assert checkpoint["scroll_count"] == 5


def test_completed_checkpoint_does_not_resume(tmp_path):
    crawler = make_crawler(tmp_path)

    crawler.checkpoint_manager.save(
        profile_identifier=crawler.checkpoint_identifier,
        profile_url=crawler.profile_url,
        status="completed_visible_range",
        scroll_count=5,
    )

    assert crawler.get_resume_checkpoint() is None


def test_restore_feed_position_replays_saved_scrolls(tmp_path):
    crawler = make_crawler(tmp_path)

    crawler.scroll_feed_container = MagicMock(
        return_value={"moved": True}
    )
    crawler.check_access = MagicMock()

    restored = crawler.restore_feed_position({
        "scroll_count": 3
    })

    assert restored == 3
    assert crawler.scroll_feed_container.call_count == 3
