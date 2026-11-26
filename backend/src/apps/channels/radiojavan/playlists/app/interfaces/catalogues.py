from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.radiojavan.playlists.domain.members import (
    RadioJavanPlaylistType,
)
from src.shared.media.results import MediaCollection


class IRadioJavanPlaylistCatalogue(Protocol):
    async def playlist(
        self,
        identity: str,
        api_key: SecretStr | None = None,
        *,
        kind: RadioJavanPlaylistType,
    ) -> MediaCollection: ...
