from pathlib import Path
from typing import Protocol

from downloader_bot.domain.screens import Screen
from downloader_contracts.access import DownloadAccessView
from downloader_contracts.api import (
    Admission,
    DeliveryRequest,
    DeliveryResult,
    JobPage,
    JobView,
    LibraryPage,
    Notice,
    ProgressNotice,
    ReplayRequest,
    SourceReport,
)
from downloader_contracts.media import MediaMetadata
from downloader_contracts.playlists import (
    PlaylistCreate,
    PlaylistDownload,
    PlaylistRetry,
    PlaylistView,
)
from downloader_contracts.quality import DownloadProfile, MediaOptions
from downloader_contracts.reminders import (
    MembershipResult,
    ReminderRequest,
    ReminderResult,
)
from downloader_contracts.tips import (
    TipCheckout,
    TipCreate,
    TipReceipt,
    TipRefund,
    TipView,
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
    async def playlist_download_new(
        self, owner: int, id: str, body: PlaylistDownload
    ) -> JobView: ...
    async def playlist_retry_failed(
        self, owner: int, job_id: str, body: PlaylistRetry
    ) -> JobView: ...
    async def playlist_add_library_item(
        self, owner: int, playlist_id: str, item_id: str, revision: int
    ) -> PlaylistView: ...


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
    async def download_new(
        self,
        owner: int,
        id: str,
        revision: int,
        callback_id: str,
        message_id: int,
    ) -> JobView: ...
    async def retry_failed(
        self, owner: int, job_id: str, callback_id: str, message_id: int
    ) -> JobView: ...
    async def add_library_item(
        self, owner: int, playlist_id: str, item_id: str, revision: int
    ) -> PlaylistView: ...


class RemoteDownloads(Protocol):
    async def media_options(self, url: str) -> MediaOptions: ...
    async def source_report(self, owner: int) -> SourceReport: ...
    async def get(self, owner: int, id: str) -> JobView: ...
    async def page(self, owner: int, offset: int) -> JobPage: ...
    async def admit(self, body: Admission) -> JobView: ...
    async def jobs(self, owner: int) -> list[JobView]: ...
    async def usage(self, owner: int) -> dict[str, int]: ...
    async def cancel(self, owner: int, id: str) -> None: ...
    async def library(
        self, owner: int, term: str, offset: int
    ) -> LibraryPage: ...
    async def replay(
        self, owner: int, id: str, body: ReplayRequest
    ) -> JobView: ...


class IDownloadRequests(Protocol):
    async def media_options(self, url: str) -> MediaOptions: ...
    async def source_report(self, owner: int) -> SourceReport: ...
    async def get(self, owner: int, id: str) -> JobView: ...
    async def page(self, owner: int, offset: int) -> JobPage: ...
    async def submit(
        self,
        owner: int,
        message_id: int | str,
        text: str,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobView: ...
    async def jobs(self, owner: int) -> list[JobView]: ...
    async def usage(self, owner: int) -> dict[str, int]: ...
    async def cancel(self, owner: int, id: str) -> None: ...
    async def library(
        self, owner: int, term: str, offset: int
    ) -> LibraryPage: ...
    async def replay(
        self, owner: int, id: str, callback_id: str, status_message_id: int
    ) -> JobView: ...


class IDocumentDelivery(Protocol):
    async def send(self, request: DeliveryRequest) -> DeliveryResult: ...


class IUserNotices(Protocol):
    async def notice(self, request: Notice) -> bool: ...


class SharedArtifacts(Protocol):
    def verified_path(self, request: DeliveryRequest) -> Path | None: ...


class TelegramDocuments(Protocol):
    async def send_file(
        self,
        owner: int,
        path: Path | None,
        filename: str,
        caption: str,
        *,
        file_id: str | None = None,
        media: MediaMetadata | None = None,
        details_action: str | None = None,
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


class RemoteTips(Protocol):
    async def tip_scan_offset(self) -> int: ...
    async def tip_scan_advance(self, expected: int, offset: int) -> None: ...
    async def tip_refund(self, body: TipRefund) -> None: ...
    async def tip_create(self, owner: int, body: TipCreate) -> TipView: ...
    async def tip_check(self, body: TipCheckout) -> None: ...
    async def tip_capture(self, body: TipReceipt) -> TipView: ...
    async def tip_support(self, owner: int, text: str) -> None: ...


class ITipRequests(Protocol):
    async def create(self, owner: int, key: str, amount: int) -> TipView: ...
    async def check(self, body: TipCheckout) -> None: ...
    async def capture(self, body: TipReceipt) -> TipView: ...
    async def support(self, owner: int, text: str) -> None: ...


class StarPage(Protocol):
    @property
    def count(self) -> int: ...
    @property
    def receipts(self) -> tuple[TipReceipt | TipRefund, ...]: ...


class StarLedger(Protocol):
    async def page(self, offset: int) -> StarPage: ...


class IStarRecovery(Protocol):
    async def recover_once(self) -> None: ...


class IMembershipChecks(Protocol):
    async def download_access(self, owner: int) -> DownloadAccessView: ...


class IReminderTransport(Protocol):
    async def membership(
        self, owner: int, channel: str
    ) -> MembershipResult: ...
    async def send(self, request: ReminderRequest) -> ReminderResult: ...
