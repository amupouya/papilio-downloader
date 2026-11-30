from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaCollection


class IRadioJavanPlaylists(Protocol):
    async def playlist(
        self, playlist_id: str, api_key: SecretStr | None = None
    ) -> MediaCollection: ...

    async def video_playlist(
        self, playlist_id: str, api_key: SecretStr | None = None
    ) -> MediaCollection: ...
