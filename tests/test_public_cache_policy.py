import pytest

from src.modules.sources.domain.sharing import public_candidate


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abcdefghijk&si=tracking",
        "https://vt.tiktok.com/ZS48Un7Ug/",
        "https://soundcloud.com/artist/track",
        "https://x.com/creator/status/123",
    ],
)
def test_known_unauthenticated_links_can_be_public_candidates(url):
    assert public_candidate(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abcdefghijk&token=secret",
        "https://soundcloud.com/artist/track?secret_token=secret",
        "https://files.example.org/video.mp4?signature=secret",
        "https://example.org/video-page",
    ],
)
def test_signed_and_unknown_inputs_remain_owner_scoped(url):
    assert not public_candidate(url)


def test_configured_youtube_authentication_prevents_cross_owner_reuse():
    assert not public_candidate("https://youtu.be/abcdefghijk", True)
    assert not public_candidate("https://open.spotify.com/track/abc", True)
