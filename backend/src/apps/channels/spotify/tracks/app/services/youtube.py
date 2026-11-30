from pydantic import SecretStr

from src.apps.channels.spotify.tracks.domain.identity import (
    same_artist,
    same_duration,
    same_title,
)
from src.apps.channels.spotify.tracks.domain.models.tracks import SpotifyTrack
from src.apps.channels.youtube.audio.app.interfaces.reads import IYouTubeAudio
from src.apps.channels.youtube.search.app.interfaces.reads import (
    IYouTubeSearch,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import SearchPage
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
        page = await self.search.search(SearchRequest(query=query))
        checked: set[str] = set()
        for number in range(2):
            if isinstance(page, SearchFailure):
                break
            for video_id in self._matching_ids(track, page):
                if video_id in checked:
                    continue
                if len(checked) == 6:
                    break
                checked.add(video_id)
                try:
                    asset = await self.audio.select(video_id, session=session)
                except MediaSourceError:
                    continue
                if (
                    same_title(track, asset.title)
                    and same_artist(
                        track, asset.artist, credits=asset.metadata.artists
                    )
                    and same_duration(track, asset.duration_seconds)
                ):
                    return asset
            if number == 1 or page.next_cursor is None or len(checked) == 6:
                break
            page = await self.search.next_page(page.next_cursor)
        raise MediaSourceError("spotify_recording_match_unavailable")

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
