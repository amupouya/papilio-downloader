from collections import defaultdict, deque

from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.dtos.requests import DownloadReady
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles


class DownloadJobAdmission:
    def __init__(
        self,
        profiles: IUserProfiles,
        records: IDownloadJobRecords,
        outbox: OutboxWriter,
    ) -> None:
        self.profiles = profiles
        self.records = records
        self.outbox = outbox

    @transactional
    async def register(
        self,
        profile_id: int,
        source_url: str,
    ) -> int:
        """Record the download and its event in the same transaction."""
        await self.profiles.get_by_id(profile_id)
        saved = await self.records.create(
            DownloadJobModel(
                profile_id=profile_id,
                source_url=source_url,
                status=DownloadStatus.READY,
            )
        )
        await self.outbox.append(
            download_ready, DownloadReady(download_id=saved.id)
        )
        return saved.id

    @transactional
    async def register_batch(
        self,
        profile_id: int,
        source_urls: tuple[str, ...],
    ) -> tuple[int, ...]:
        """Register a bounded group after checking its single owner.

        Args:
            profile_id: Registered owner of all entries.
            source_urls: Validated links in text order, including repeats.
        Returns:
            Job IDs in input order. Identical sources receive distinct IDs
            and are assigned in ID order without trusting SQL return order.
        """
        if not source_urls:
            return ()
        await self.profiles.get_by_id(profile_id)
        rows = await self.records.bulk_create(
            [
                DownloadJobModel(
                    profile_id=profile_id,
                    source_url=url,
                    status=DownloadStatus.READY,
                )
                for url in source_urls
            ]
        )
        by_url: dict[str, deque[int]] = defaultdict(deque)
        for row in sorted(rows, key=lambda row: row.id):
            by_url[row.source_url].append(row.id)
        ids = tuple(by_url[url].popleft() for url in source_urls)
        await self.outbox.append_batch(
            download_ready, [DownloadReady(download_id=id) for id in ids]
        )
        return ids

    @transactional
    async def enqueue_ready(
        self,
        profile_id: int,
        download_id: int,
    ) -> bool:
        """Register another event only for an owned, ready job."""
        if not await self.records.is_owned_ready(profile_id, download_id):
            return False
        await self.outbox.append(
            download_ready, DownloadReady(download_id=download_id)
        )
        return True

    @transactional
    async def cancel_ready(
        self,
        profile_id: int,
        download_id: int,
    ) -> bool:
        """Cancel an owned ready job before the worker claims it."""
        cancelled = await self.records.cancel_ready(profile_id, download_id)
        return cancelled
