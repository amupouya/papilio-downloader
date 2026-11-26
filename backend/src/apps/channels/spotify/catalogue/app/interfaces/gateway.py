from typing import Literal, Protocol

from pydantic import SecretStr

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyPage,
)

CollectionKind = Literal["album", "playlist"]


class ISpotifyGateway(Protocol):
    async def page(
        self,
        kind: CollectionKind,
        media_id: str,
        token: SecretStr | None,
        next_url: str | None,
    ) -> SpotifyPage: ...
