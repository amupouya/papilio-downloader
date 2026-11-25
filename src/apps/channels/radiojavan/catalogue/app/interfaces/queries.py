from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset, MediaCollection


class IRadioJavan(Protocol):
    async def song(self, slug: str, api_key: SecretStr) -> MediaAsset: ...

    async def video(self, slug: str, api_key: SecretStr) -> MediaAsset: ...

    async def podcast(self, slug: str, api_key: SecretStr) -> MediaAsset: ...

    async def playlist(
        self, playlist_id: str, api_key: SecretStr
    ) -> MediaCollection: ...

    async def video_playlist(
        self, playlist_id: str, api_key: SecretStr
    ) -> MediaCollection: ...

    async def short_link(
        self, code: str, api_key: SecretStr
    ) -> MediaAsset | MediaCollection: ...
