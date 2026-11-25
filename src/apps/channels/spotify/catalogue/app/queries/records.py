import re
from collections.abc import AsyncIterator
from dataclasses import replace

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.app.interfaces.gateway import (
    CollectionKind,
    ISpotifyGateway,
)
from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)
from src.shared.media.errors import MediaSourceError


def _check(media_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9]{22}", media_id):
        raise MediaSourceError("invalid_spotify_identity")


class SpotifyCatalogue:
    def __init__(self, gateway: ISpotifyGateway) -> None:
        self.gateway = gateway

    async def track(self, track_id: str) -> SpotifyTrack:
        """Read public track metadata from its Spotify identity."""
        _check(track_id)
        return await self.gateway.track(track_id)

    def album(
        self, album_id: str, token: SecretStr
    ) -> AsyncIterator[SpotifyTrack]:
        """Read album tracks in source order through official pagination."""
        return self._items("album", album_id, token)

    def playlist(
        self, playlist_id: str, token: SecretStr
    ) -> AsyncIterator[SpotifyTrack]:
        """Read every authorized playlist entry in order."""
        return self._items("playlist", playlist_id, token)

    async def _items(
        self, kind: CollectionKind, media_id: str, token: SecretStr
    ) -> AsyncIterator[SpotifyTrack]:
        _check(media_id)
        position = 0
        next_url = None
        total = None
        artwork_url = None
        visited: set[str] = set()
        while True:
            page = await self.gateway.page(kind, media_id, token, next_url)
            artwork_url = artwork_url or page.artwork_url
            if total is not None and total != page.total:
                raise MediaSourceError("spotify_collection_changed")
            total = page.total
            position += len(page.items)
            if position > total or (
                page.next_url is None and position != total
            ):
                raise MediaSourceError("incomplete_spotify_collection")
            if page.next_url is not None:
                if page.next_url in visited or not page.items:
                    raise MediaSourceError("repeated_spotify_cursor")
                visited.add(page.next_url)
            for item in page.items:
                yield (
                    replace(item, artwork_url=artwork_url)
                    if (artwork_url and item.artwork_url is None)
                    else item
                )
            next_url = page.next_url
            if next_url is None:
                break
