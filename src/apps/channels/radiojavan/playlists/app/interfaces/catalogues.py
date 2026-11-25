from typing import Literal, Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaCollection

RadioJavanPlaylistType = Literal["mp3", "video"]


class IRadioJavanPlaylistCatalogue(Protocol):
    async def playlist(
        self,
        identity: str,
        api_key: SecretStr,
        *,
        kind: RadioJavanPlaylistType,
    ) -> MediaCollection: ...
