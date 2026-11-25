from typing import Literal, Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
    SpotifyTrack,
)

CollectionKind = Literal["album", "playlist"]


class ISpotifyGateway(Protocol):
    async def track(self, track_id: str) -> SpotifyTrack: ...

    async def page(
        self,
        kind: CollectionKind,
        media_id: str,
        token: SecretStr,
        next_url: str | None,
    ) -> SpotifyPage: ...
