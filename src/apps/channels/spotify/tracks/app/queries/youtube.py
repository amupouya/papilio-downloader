from pydantic import SecretStr

from src.apps.channels.spotify.tracks.domain.identity import (
    same_artist,
    same_duration,
    same_title,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.apps.channels.youtube.audio.app.interfaces.queries import (
    IYouTubeAudio,
)
from src.apps.channels.youtube.search.app.interfaces.queries import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class YouTubeMatches:
    def __init__(self, search: IYouTubeSearch, audio: IYouTubeAudio) -> None:
        self.search = search
        self.audio = audio

    async def select(
        self,
        track: SpotifyTrack,
        query: str,
        *,
        session: SecretStr | None = None,
    ) -> MediaAsset:
        """Select the same recording, optionally using a YouTube session."""
        try:
            page = await self.search.search(SearchRequest(query=query))
        except YouTubeSearchError:
            raise MediaSourceError(
                "spotify_recording_match_unavailable"
            ) from None
        for hit in page.items[:10]:
            if (
                hit.is_short
                or not same_title(track, hit.title)
                or not same_duration(track, hit.duration_seconds)
            ):
                continue
            try:
                asset = await self.audio.select(hit.video_id, session=session)
            except MediaSourceError:
                continue
            if (
                same_title(track, asset.title)
                and same_artist(track, asset.artist)
                and same_duration(track, asset.duration_seconds)
            ):
                return asset
        raise MediaSourceError("spotify_recording_match_unavailable")
