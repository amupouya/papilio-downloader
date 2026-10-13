import re
from uuid import UUID

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.interfaces import RemotePlaylists
from downloader_contracts.api import JobView
from downloader_contracts.playlists import (
    PlaylistCreate,
    PlaylistDownload,
    PlaylistView,
)


class PlaylistRequests:
    def __init__(self, remote: RemotePlaylists, bot_id: int):
        self.remote, self.bot_id = remote, bot_id

    async def list(self, owner: int) -> list[PlaylistView]:
        return await self.remote.playlist_list(owner)

    async def get(self, owner: int, id: str) -> PlaylistView:
        return await self.remote.playlist_get(owner, str(UUID(id)))

    async def create(
        self, owner: int, message_id: int, title: str
    ) -> PlaylistView:
        title = " ".join(title.split())
        if not 1 <= len(title) <= 80:
            raise DownloadRequestFailed("invalid_playlist_title")
        return await self.remote.playlist_create(
            owner,
            PlaylistCreate(
                request_key=f"tg:playlist:{self.bot_id}:{message_id}",
                title=title,
            ),
        )

    async def add(
        self, owner: int, id: str, revision: int, text: str
    ) -> PlaylistView:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if (
            not lines
            or len(lines) > 50
            or any(
                not re.fullmatch(r"https?://[^\s<>]{1,2040}", line)
                for line in lines
            )
        ):
            raise DownloadRequestFailed("playlist_links_required")
        return await self.remote.playlist_change(
            owner, str(UUID(id)), "add", {"revision": revision, "urls": lines}
        )

    async def change(
        self, owner: int, id: str, action: str, data: dict
    ) -> PlaylistView:
        return await self.remote.playlist_change(
            owner, str(UUID(id)), action, data
        )

    async def delete(self, owner: int, id: str, revision: int) -> None:
        await self.remote.playlist_delete(owner, str(UUID(id)), revision)

    async def download(
        self,
        owner: int,
        id: str,
        revision: int,
        callback_id: str,
        message_id: int,
    ) -> JobView:
        request = PlaylistDownload(
            revision=revision,
            request_key=f"tg:pl-download:{self.bot_id}:{callback_id}",
            status_message_id=message_id,
        )
        try:
            return await self.remote.playlist_download(
                owner, str(UUID(id)), request
            )
        except DownloadRequestFailed as error:
            if str(error) != "backend_unavailable":
                raise
            return await self.remote.playlist_download(
                owner, str(UUID(id)), request
            )
