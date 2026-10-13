from pathlib import Path
from typing import Protocol

from downloader_bot.domain.screens import Screen
from downloader_contracts.api import (
    Admission,
    DeliveryRequest,
    DeliveryResult,
    JobPage,
    JobView,
    Notice,
    ProgressNotice,
    SourceReport,
)
from downloader_contracts.playlists import (
    PlaylistCreate,
    PlaylistDownload,
    PlaylistView,
)


class RemotePlaylists(Protocol):
    async def playlist_list(self, owner: int) -> list[PlaylistView]: ...
    async def playlist_get(self, owner: int, id: str) -> PlaylistView: ...
    async def playlist_create(
        self, owner: int, body: PlaylistCreate
    ) -> PlaylistView: ...
    async def playlist_change(
        self, owner: int, id: str, action: str, data: dict
    ) -> PlaylistView: ...
    async def playlist_delete(
        self, owner: int, id: str, revision: int
    ) -> None: ...
    async def playlist_download(
        self, owner: int, id: str, body: PlaylistDownload
    ) -> JobView: ...


class IPlaylistRequests(Protocol):
    async def list(self, owner: int) -> list[PlaylistView]: ...
    async def get(self, owner: int, id: str) -> PlaylistView: ...
    async def create(
        self, owner: int, message_id: int, title: str
    ) -> PlaylistView: ...
    async def add(
        self, owner: int, id: str, revision: int, text: str
    ) -> PlaylistView: ...
    async def change(
        self, owner: int, id: str, action: str, data: dict
    ) -> PlaylistView: ...
    async def delete(self, owner: int, id: str, revision: int) -> None: ...
    async def download(
        self,
        owner: int,
        id: str,
        revision: int,
        callback_id: str,
        message_id: int,
    ) -> JobView: ...


class RemoteDownloads(Protocol):
    async def source_report(self, owner: int) -> SourceReport: ...
    async def get(self, owner: int, id: str) -> JobView: ...
    async def page(self, owner: int, offset: int) -> JobPage: ...
    async def admit(self, body: Admission) -> JobView: ...
    async def jobs(self, owner: int) -> list[JobView]: ...
    async def usage(self, owner: int) -> dict[str, int]: ...
    async def cancel(self, owner: int, id: str) -> None: ...


class IDownloadRequests(Protocol):
    async def source_report(self, owner: int) -> SourceReport: ...
    async def get(self, owner: int, id: str) -> JobView: ...
    async def page(self, owner: int, offset: int) -> JobPage: ...
    async def submit(
        self,
        owner: int,
        message_id: int,
        text: str,
        status_message_id: int | None = None,
    ) -> JobView: ...
    async def jobs(self, owner: int) -> list[JobView]: ...
    async def usage(self, owner: int) -> dict[str, int]: ...
    async def cancel(self, owner: int, id: str) -> None: ...


class IDocumentDelivery(Protocol):
    async def send(self, request: DeliveryRequest) -> DeliveryResult: ...


class IUserNotices(Protocol):
    async def notice(self, request: Notice) -> bool: ...


class SharedArtifacts(Protocol):
    def verified_path(self, request: DeliveryRequest) -> Path | None: ...


class TelegramDocuments(Protocol):
    async def send_file(
        self, owner: int, path: Path, filename: str, caption: str
    ) -> DeliveryResult: ...


class TelegramMessages(Protocol):
    async def edit(
        self, owner: int, message_id: int, screen: Screen
    ) -> bool: ...
    async def notify(self, owner: int, text: str) -> bool: ...


class IProgressMessages(Protocol):
    async def update(
        self, notice: ProgressNotice, force: bool = False
    ) -> bool: ...
