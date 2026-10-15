from typing import Protocol

from downloader_contracts.api import JobView
from downloader_contracts.playlists import (
    PlaylistAdd,
    PlaylistDownload,
    PlaylistShareUpdate,
    PlaylistShareView,
    SharedPlaylistView,
)


class IShareRequests(Protocol):
    async def share_publish(
        self, owner: int, id: str, body: PlaylistShareUpdate
    ) -> PlaylistShareView: ...
    async def share_revoke(self, owner: int, id: str) -> None: ...
    async def shared_view(
        self, actor: int, token: str
    ) -> SharedPlaylistView: ...
    async def shared_add(
        self, actor: int, token: str, body: PlaylistAdd
    ) -> SharedPlaylistView: ...
    async def shared_download(
        self, actor: int, token: str, body: PlaylistDownload
    ) -> JobView: ...
