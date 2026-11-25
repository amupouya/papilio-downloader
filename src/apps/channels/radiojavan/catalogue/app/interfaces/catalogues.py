from typing import Literal, Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset, MediaCollection

RadioJavanType = Literal["mp3", "video", "podcast"]
RadioJavanPlaylistType = Literal["mp3", "video"]


class IRadioJavanCatalogue(Protocol):
    async def media(
        self, kind: RadioJavanType, identity: str, api_key: SecretStr
    ) -> MediaAsset: ...

    async def playlist(
        self,
        identity: str,
        api_key: SecretStr,
        *,
        kind: RadioJavanPlaylistType,
    ) -> MediaCollection: ...

    async def expand(self, url: str) -> str: ...
