
import pytest

from crawler.url_resolver import FacebookURLResolver


@pytest.fixture
def resolver():
    return FacebookURLResolver()


def test_username_profile(resolver):

    result = resolver.resolve(
        "https://www.facebook.com/TinyTrouble3/reels/"
    )



    assert result.url_type == "profile"
    assert result.username == "TinyTrouble3"


def test_numeric_profile(resolver):

    result = resolver.resolve(
        "https://www.facebook.com/profile.php?id=61596767847159"
    )

    assert result.url_type == "profile"
    assert result.profile_id == "61596767847159"


def test_reel_url(resolver):

    result = resolver.resolve(
        "https://www.facebook.com/reel/123456789"
    )

    assert result.url_type == "video"
    assert result.video_id == "123456789"


def test_watch_url(resolver):

    result = resolver.resolve(
        "https://www.facebook.com/watch/?v=987654321"
    )

    assert result.url_type == "video"
    assert result.video_id == "987654321"


def test_invalid_domain(resolver):

    with pytest.raises(ValueError):
        resolver.resolve("https://google.com")


def test_missing_profile_id(resolver):

    with pytest.raises(ValueError):
        resolver.resolve("https://www.facebook.com/profile.php")
