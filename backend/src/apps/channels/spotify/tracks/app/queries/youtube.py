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
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchFailure,
    SearchPage,
)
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
        candidates = await self._candidates(track, query)
        for video_id in candidates:
            try:
                asset = await self.audio.select(video_id, session=session)
            except MediaSourceError:
                continue
            if (
                same_title(track, asset.title)
                and same_artist(track, asset.artist)
                and same_duration(track, asset.duration_seconds)
            ):
                return asset
        raise MediaSourceError("spotify_recording_match_unavailable")

    async def _candidates(
        self, track: SpotifyTrack, query: str
    ) -> tuple[str, ...]:
        page = await self.search.search(SearchRequest(query=query))
        if isinstance(page, SearchFailure):
            raise MediaSourceError("spotify_recording_match_unavailable")
        items = self._matching_ids(track, page)
        if len(items) < 2 and page.next_cursor is not None:
            next_page = await self.search.next_page(page.next_cursor)
            if isinstance(next_page, SearchFailure):
                raise MediaSourceError("spotify_recording_match_unavailable")
            items.extend(self._matching_ids(track, next_page))
        return tuple(dict.fromkeys(items))[:6]

    @staticmethod
    def _matching_ids(track: SpotifyTrack, page: SearchPage) -> list[str]:
        candidates = []
        for hit in page.items:
            if (
                hit.is_short
                or not same_title(track, hit.title)
                or not same_duration(track, hit.duration_seconds)
            ):
                continue
            candidates.append(hit.video_id)
        return candidates
