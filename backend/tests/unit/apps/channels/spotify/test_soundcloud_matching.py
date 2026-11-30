from unittest.mock import Mock

import pytest

from src.apps.channels.soundcloud.search.app.interfaces.reads import (
    ISoundCloudSearch,
)
from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.reads import (
    ISoundCloudTracks,
)
from src.apps.channels.spotify.tracks.app.services.matching import (
    SpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.services.youtube import (
    YouTubeMatches,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaCollection
from src.shared.media.search import MediaHit, MediaSearchPage

pytestmark = pytest.mark.unit


async def test_checks_the_next_page_when_the_matching_hit_has_no_audio() -> (
    None
):
    search = Mock(spec=ISoundCloudSearch)
    tracks = Mock(spec=ISoundCloudTracks)
    youtube = Mock(spec=YouTubeMatches)
    cursor = SearchCursor("https://api-v2.soundcloud.com/page", "fixture")
    first = MediaHit(
        "1", "Song", "https://soundcloud.com/artist/first", "Artist", 100
    )
    second = MediaHit(
        "2", "Song", "https://soundcloud.com/artist/second", "Artist", 100
    )
    search.search.return_value = MediaSearchPage((first,), cursor)
    search.next_page.return_value = MediaSearchPage((first, second), None)
    asset = MediaAsset(
        "https://media.sndcdn.com/recording.mp3",
        MediaKind.AUDIO,
        "mp3",
        title="Song",
        artist="Artist",
        duration_seconds=100,
    )
    tracks.track.side_effect = [
        MediaSourceError("recording_unavailable"),
        MediaCollection((asset,)),
    ]
    result = await SpotifyMatching(search, tracks, youtube).match(
        SpotifyTrack("fixture", "Song", ("Artist",), 100)
    )
    assert result.audio is asset
    search.next_page.assert_awaited_once_with(cursor)
    assert tracks.track.await_count == 2
    youtube.select.assert_not_awaited()
