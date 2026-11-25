import pytest

from src.apps.channels.spotify.tracks.domain.identity import same_title
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("title", "same"),
    [
        ("Original Artist - My Song (Official Music Video)", True),
        ("Original Artist - My Song (Official Lyric Video)", True),
        ("My Song [Official Audio]", True),
        ("My Song (Live)", False),
        ("My Song (Remix) [Official Audio]", False),
        ("My Song (Live) [Official Lyric Video]", False),
        ("Other Artist - My Song (Official Audio)", False),
    ],
)
def test_matches_publisher_labels_without_accepting_other_versions(
    title: str, same: bool
) -> None:
    track = SpotifyTrack("one", "My Song", ("Original Artist",), 111)
    assert same_title(track, title) is same
