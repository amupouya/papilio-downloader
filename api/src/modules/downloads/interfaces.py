from datetime import datetime
from typing import Protocol

from downloader_contracts.access import DownloadAccessView
from downloader_contracts.api import (
    JobPage,
    LibraryPage,
    SourceReport,
    TransferProgress,
)
from downloader_contracts.messaging import Message
from downloader_contracts.playlists import PlaylistMemberView
from downloader_contracts.quality import DownloadProfile
from downloader_contracts.reminders import MembershipResult
from src.modules.downloads.domain.changes import JobChange, RecoveryChange
from src.modules.downloads.domain.records import (
    AdmissionLoad,
    JobRecord,
    PlaylistInput,
)
from src.modules.downloads.domain.reports import DeliveredSource
from src.modules.sources.interfaces import Progress, SourceFile


class IDownloadMembership(Protocol):
    async def membership(
        self, owner: int, channel: str
    ) -> MembershipResult: ...


class IDownloadAccess(Protocol):
    async def check(self, owner: int) -> DownloadAccessView: ...
    async def require(self, owner: int) -> None: ...


class ICachedMedia(Protocol):
    async def get_file(
        self, owner: int, id: str, token: str, url: str, progress: Progress
    ) -> SourceFile | None: ...


class Jobs(Protocol):
    async def gate(self) -> None: ...
    async def by_key(self, owner: int, key: str) -> JobRecord | None: ...
    async def capacity(
        self, owner: int, *, telegram_ready: bool = False
    ) -> None: ...
    async def insert(self, job: JobRecord, key: str) -> None: ...
    async def get(self, id: str, lock: bool = False) -> JobRecord | None: ...
    async def by_owner(
        self, owner: int, offset: int = 0, limit: int = 10
    ) -> list[JobRecord]: ...
    async def claim(self, id: str, token: str) -> JobRecord | None: ...
    async def progress(
        self,
        id: str,
        token: str,
        size: int,
        snapshot: TransferProgress | None = None,
    ) -> bool: ...
    async def delivering(
        self,
        id: str,
        token: str,
        size: int,
        filename: str,
        source_url: str | None = None,
        media: dict | None = None,
    ) -> bool: ...
    async def start_delivery(
        self, id: str, token: str
    ) -> JobRecord | None: ...
    async def delivery_progress(
        self, id: str, token: str, sent_items: int
    ) -> bool: ...

    async def finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
    ) -> bool: ...
    async def cancel(self, id: str, owner: int) -> str: ...
    async def recover(self) -> list[str]: ...


class JobData(Protocol):
    async def by_artifact_token(self, token: str) -> JobRecord | None: ...

    async def active_transfer(
        self, owner: int, url: str, profile: str, public: bool
    ) -> JobRecord | None: ...
    async def followers(self, leader: str) -> tuple[JobRecord, ...]: ...
    async def waiting_leaders(self) -> tuple[str, ...]: ...
    async def release_followers(
        self, ids: tuple[str, ...], ready: bool
    ) -> None: ...
    async def move_followers(self, previous: str, leader: str) -> None: ...
    async def by_prepare_event(self, event: str) -> JobRecord | None: ...
    async def admission_load(
        self,
        owner: int,
        statuses: tuple[str, ...],
        *,
        telegram_ready: bool | None = None,
    ) -> AdmissionLoad: ...
    async def retryable_children(
        self, owner: int, parent: str
    ) -> tuple[str, ...]: ...
    async def by_ids(self, ids: tuple[str, ...]) -> tuple[JobRecord, ...]: ...
    async def library_members(
        self, owner: int, urls: tuple[str, ...]
    ) -> list[JobRecord]: ...
    async def completed_collection(
        self, owner: int, url: str, since: datetime
    ) -> JobRecord | None: ...

    async def collection_settlements(self, limit: int) -> list[JobRecord]: ...

    async def cache_candidates(
        self, owner: int, url: str, since: datetime, profile: str = "auto"
    ) -> list[JobRecord]: ...

    async def protected_artifacts(self) -> tuple[str, ...]: ...

    async def library(
        self, owner: int, term: str, offset: int, limit: int
    ) -> list[JobRecord]: ...

    async def known_member_urls(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]: ...

    async def delivered_sources(
        self, owner: int
    ) -> tuple[DeliveredSource, ...]: ...
    async def gate(self) -> None: ...
    async def by_key(self, owner: int, key: str) -> JobRecord | None: ...
    async def active_owners(self, statuses: tuple[str, ...]) -> list[int]: ...
    async def insert(self, job: JobRecord, key: str) -> None: ...
    async def get(self, id: str, lock: bool = False) -> JobRecord | None: ...
    async def by_owner(
        self, owner: int, offset: int = 0, limit: int = 10
    ) -> list[JobRecord]: ...
    async def change(self, id: str, change: JobChange) -> None: ...
    async def recover_expired(
        self, before: datetime, status: str, change: RecoveryChange
    ) -> None: ...
    async def pending(self, status: str, limit: int) -> list[str]: ...


class IDownloadCommands(Protocol):
    async def find_request(self, owner: int, key: str) -> JobRecord | None: ...
    async def admit_playlist(
        self,
        owner: int,
        key: str,
        playlist: PlaylistInput,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobRecord: ...
    async def admit(
        self,
        owner: int,
        key: str,
        url: str,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobRecord: ...
    async def replay(
        self,
        owner: int,
        id: str,
        key: str,
        status_message_id: int | None = None,
    ) -> JobRecord: ...
    async def cancel(self, owner: int, id: str) -> str: ...


class IDownloadQueries(Protocol):
    async def playlist_members(
        self, owner: int, urls: tuple[str, ...]
    ) -> list[PlaylistMemberView]: ...
    async def media(self, owner: int, id: str, index: int) -> dict | None: ...
    async def source_report(self, owner: int) -> SourceReport: ...
    async def page(self, owner: int, offset: int) -> JobPage: ...
    async def get(self, owner: int, id: str) -> JobRecord: ...
    async def jobs(self, owner: int) -> list[JobRecord]: ...
    async def usage(self, owner: int) -> dict[str, int]: ...
    async def library(
        self, owner: int, term: str = "", offset: int = 0
    ) -> LibraryPage: ...
    async def known_member_urls(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]: ...
    async def retry_members(
        self, owner: int, job_id: str
    ) -> tuple[str, ...]: ...


class IDownloadWorker(Protocol):
    async def clean_artifacts(self) -> int: ...

    async def process(
        self,
        id: str,
        token: str | None = None,
        *,
        queued_delivery: bool = False,
        fast_only: bool = False,
    ) -> Message | None: ...
    async def pending(self) -> list[str]: ...
