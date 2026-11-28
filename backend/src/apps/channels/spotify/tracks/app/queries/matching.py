from urllib.parse import urlsplit

from pydantic import SecretStr

from src.apps.channels.soundcloud.search.app.interfaces.queries import (
    ISoundCloudSearch,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
)
from src.apps.channels.spotify.tracks.app.queries.youtube import (
    YouTubeMatches,
)
from src.apps.channels.spotify.tracks.domain.identity import (
    same_artist,
    same_duration,
    same_title,
)
from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset
from src.shared.media.search import MediaHit, MediaSearchRequest


class SpotifyMatching:
    def __init__(
        self,
        search: ISoundCloudSearch,
        tracks: ISoundCloudTracks,
        youtube: YouTubeMatches,
    ) -> None:
        self.search = search
        self.tracks = tracks
        self.youtube = youtube

    async def match(
        self, track: SpotifyTrack, *, youtube_session: SecretStr | None = None
    ) -> SpotifyMatch:
        """Check the recording identity before selecting full audio."""
        lead = track.artists[0] if track.artists else ""
        phrase = f"{lead} {track.title}".strip()[:200]
        try:
            asset = await self._soundcloud(track, phrase)
        except MediaSourceError:
            asset = await self.youtube.select(
                track, phrase, session=youtube_session
            )
            channel = DownloadChannel.YOUTUBE
        else:
            channel = DownloadChannel.SOUNDCLOUD
        return SpotifyMatch(track, asset, channel)

    async def _soundcloud(self, track: SpotifyTrack, query: str) -> MediaAsset:
        page = await self.search.search(MediaSearchRequest(query=query))
        checked: set[str] = set()
        for number in range(3):
            for hit in page.items:
                if len(checked) == 6:
                    break
                if (
                    hit.id in checked
                    or not same_title(track, hit.title)
                    or not same_artist(track, hit.artist)
                    or not same_duration(track, hit.duration_seconds)
                ):
                    continue
                checked.add(hit.id)
                try:
                    result = await self._soundcloud_recording(track, hit)
                    return result
                except MediaSourceError:
                    continue
            if len(checked) == 6 or page.next_cursor is None or number == 2:
                break
            page = await self.search.next_page(page.next_cursor)
        raise MediaSourceError("spotify_recording_match_unavailable")

    async def _soundcloud_recording(
        self, track: SpotifyTrack, hit: MediaHit
    ) -> MediaAsset:
        target = urlsplit(hit.url)
        parts = target.path.strip("/").split("/")
        if (
            target.hostname not in {"soundcloud.com", "www.soundcloud.com"}
            or len(parts) != 2
        ):
            raise MediaSourceError("invalid_spotify_match_target")
        collection = await self.tracks.track(*parts)
        if len(collection.items) != 1:
            raise MediaSourceError("incomplete_spotify_recording")
        asset = collection.items[0]
        if (
            asset.kind is not MediaKind.AUDIO
            or (asset.title is not None and not same_title(track, asset.title))
            or not same_duration(track, asset.duration_seconds)
        ):
            raise MediaSourceError("incomplete_spotify_recording")
        return asset
