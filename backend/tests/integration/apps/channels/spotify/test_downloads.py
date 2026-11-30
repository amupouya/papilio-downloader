from collections.abc import AsyncIterator

import pytest
from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.app.services.downloads import (
    SpotifyDownloads,
)
from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("missing", [False, True])
async def test_playlist_selects_one_recording_at_a_time_including_duplicates(
    missing: bool,
) -> None:
    called: list[str] = []

    class Catalogue:
        async def playlist(
            self, playlist_id: str, token: SecretStr | None = None
        ) -> AsyncIterator[SpotifyTrack]:
            for i in ("first", "second", "first"):
                yield SpotifyTrack(i, i, ("artist",), 100.0)

        def album(
            self, album_id: str, token: SecretStr | None = None
        ) -> AsyncIterator[SpotifyTrack]:
            return self.playlist(album_id, token)

    class Matching:
        async def match(
            self,
            track: SpotifyTrack,
            *,
            youtube_session: SecretStr | None = None,
        ) -> SpotifyMatch:
            called.append(track.id)
            if missing and track.id == "second":
                raise MediaSourceError("spotify_recording_match_unavailable")
            return SpotifyMatch(
                track,
                MediaAsset(
                    "https://media.sndcdn.com/recording.mp3",
                    MediaKind.AUDIO,
                    "mp3",
                ),
                DownloadChannel.SOUNDCLOUD,
            )

    recordings = SpotifyDownloads(Catalogue(), Matching()).playlist("fixture")
    assert (await anext(recordings)).track.title == "first"
    assert called == ["first"]
    second = await anext(recordings)
    assert second.track.id == "second"
    assert called == ["first", "second"]
    if missing:
        assert not isinstance(second, SpotifyMatch)
        assert second.reason == "spotify_recording_match_unavailable"
    else:
        assert isinstance(second, SpotifyMatch)
    assert [m.track.id async for m in recordings] == ["first"]
    assert called == ["first", "second", "first"]
