from unittest.mock import Mock

import pytest

from src.apps.channels.spotify.tracks.app.services.youtube import (
    YouTubeMatches,
)
from src.apps.channels.spotify.tracks.domain.models.tracks import SpotifyTrack
from src.apps.channels.youtube.audio.app.interfaces.reads import IYouTubeAudio
from src.apps.channels.youtube.search.app.interfaces.reads import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import (
    SearchCursor,
    SearchItem,
    SearchPage,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.metadata import MediaMetadata
from src.shared.media.results import MediaAsset

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("first_usable", [True, False])
@pytest.mark.parametrize("publisher_credited", [True, False])
async def test_tries_each_page_before_fetching_the_next(
    first_usable: bool,
    publisher_credited: bool,
) -> None:
    search = Mock(spec=IYouTubeSearch)
    audio = Mock(spec=IYouTubeAudio)
    cursor = SearchCursor("page-2", "1", None)
    first = SearchItem("abcdefghijk", "Song", None, 100)
    second = SearchItem("lmnopqrstuv", "Song", None, 100)
    search.search.return_value = SearchPage((first,), cursor)
    search.next_page.return_value = (
        SearchFailure.UNAVAILABLE
        if first_usable
        else SearchPage((first, second), None)
    )
    original = MediaAsset(
        "https://audio.googlevideo.com/recording",
        MediaKind.AUDIO,
        "m4a",
        title="Song",
        artist="Artist, Record Label" if publisher_credited else "Artist",
        duration_seconds=100,
        metadata=MediaMetadata(
            artists=("Artist", "Record Label") if publisher_credited else (),
        ),
    )
    audio.select.side_effect = (
        [original] if first_usable else [MediaSourceError("missing"), original]
    )
    service = YouTubeMatches(search, audio)
    assert (
        await service.select(
            SpotifyTrack("id", "Song", ("Artist",), 100), "Artist Song"
        )
        is original
    )
    if first_usable:
        search.next_page.assert_not_awaited()
    else:
        search.next_page.assert_awaited_once_with(cursor)
        assert audio.select.await_count == 2
