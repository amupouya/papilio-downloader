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
