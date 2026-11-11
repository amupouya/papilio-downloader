from datetime import datetime, timedelta, timezone

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import TransferProgress
from src.config.settings import Runtime
from src.modules.downloads.domain.changes import (
    AmbiguousDelivery,
    CollectionProgress,
    DeliveryCount,
    DeliveryPreparation,
    DeliveryStarted,
    DownloadClaim,
    DownloadCompletion,
    DownloadProgress,
    InterruptedTransfer,
    QueuedCancellation,
    TransferCancellation,
)
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.interfaces import JobData


class JobService:
    def __init__(self, repository: JobData, config: Runtime | None = None):
        self.repository = repository
        self.queue_capacity = config.queue_capacity if config else 20
        self.owner_queue_capacity = (
            config.owner_queue_capacity if config else 2
        )
        self.transfer_seconds = config.transfer_seconds if config else 180
        self.delivery_seconds = config.delivery_seconds if config else 130

    async def gate(self) -> None:
        await self.repository.gate()

    async def by_key(self, owner: int, key: str) -> JobRecord | None:
        job = await self.repository.by_key(owner, key)
        return job

    async def capacity(
        self, owner: int, *, telegram_ready: bool = False
    ) -> None:
        load = await self.repository.admission_load(
            owner,
            (
                "planning",
                "queued",
                "downloading",
                "delivering",
                "delivery_queued",
                "waiting_transfer",
                "delivery_unknown",
            ),
            telegram_ready=telegram_ready,
        )
        if (
            load.total >= self.queue_capacity
            or load.owner >= self.owner_queue_capacity
        ):
            raise Rejected("busy")

    async def insert(self, job: JobRecord, key: str) -> None:
        await self.repository.insert(job, key)

    async def get(self, id: str, lock: bool = False) -> JobRecord | None:
        job = await self.repository.get(id, lock)
        return job

    async def by_owner(
        self, owner: int, offset: int = 0, limit: int = 10
    ) -> list[JobRecord]:
        jobs = await self.repository.by_owner(owner, offset, limit)
        return jobs

    @transactional
    async def claim(self, id: str, token: str) -> JobRecord | None:
        job = await self.repository.get(id, lock=True)
        if not job or job.status != "queued":
            return None
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.repository.change(
            id,
            DownloadClaim(
                token=token,
                lease_until=now
                + timedelta(seconds=self.transfer_seconds + 60),
            ),
        )
        claimed = await self.repository.get(id)
        return claimed

    @transactional
    async def progress(
        self,
        id: str,
        token: str,
        size: int,
        snapshot: TransferProgress | None = None,
    ) -> bool:
        job = await self.repository.get(id, lock=True)
        if (
            not job
            or job.token != token
            or job.status != "downloading"
            or job.cancel_requested
        ):
            return False
        change = (
            CollectionProgress(
                bytes=size,
                progress_percent=snapshot.percent,
                progress_basis=snapshot.basis,
                completed_items=snapshot.completed_items,
                total_items=snapshot.total_items,
                filename=snapshot.title or job.filename,
            )
            if snapshot is not None
            else DownloadProgress(bytes=size)
        )
        await self.repository.change(id, change)
        return True

    @transactional
    async def delivering(
        self,
        id: str,
        token: str,
        size: int,
        filename: str,
        source_url: str | None = None,
        media: dict | None = None,
    ) -> bool:
        progressing = await self.progress(id, token, size)
        if not progressing:
            return False
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.repository.change(
            id,
            DeliveryPreparation(
                filename=filename,
                lease_until=now
                + timedelta(seconds=self.delivery_seconds + 50),
                source_url=source_url,
                media=media,
            ),
        )
        return True

    @transactional
    async def start_delivery(self, id: str, token: str) -> JobRecord | None:
        job = await self.repository.get(id, lock=True)
        if (
            job is None
            or job.token != token
            or job.status != "delivery_queued"
        ):
            return None
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.repository.change(
            id,
            DeliveryStarted(
                lease_until=now + timedelta(seconds=self.delivery_seconds + 60)
            ),
        )
        current = await self.repository.get(id)
        return current

    @transactional
    async def delivery_progress(
        self, id: str, token: str, sent_items: int
    ) -> bool:
        job = await self.repository.get(id, lock=True)
        if (
            not job
            or job.token != token
            or job.status not in {"delivering", "delivery_unknown"}
        ):
            raise ValueError("collection_delivery_conflict")
        if not job.sent_items <= sent_items <= (job.total_items or 50):
            raise ValueError("Invalid delivery count")
        active = job.status == "delivering"
        lease = (
            datetime.now(timezone.utc).replace(tzinfo=None)
            + timedelta(seconds=self.delivery_seconds + 50)
            if active
            else None
        )
        await self.repository.change(
            id, DeliveryCount(sent_items=sent_items, lease_until=lease)
        )
        return active

    @transactional
    async def finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
    ) -> bool:
        job = await self.repository.get(id, lock=True)
        if (
            not job
            or job.token != token
            or job.status not in ("downloading", "delivering")
        ):
            return False
        if status == "completed" and (
            job.status != "delivering" or receipt is None or receipt <= 0
        ):
            raise ValueError("Completion requires a delivery receipt")
        await self.repository.change(
            id, DownloadCompletion(status=status, error=error, receipt=receipt)
        )
        return True

    @transactional
    async def cancel(self, id: str, owner: int) -> str:
        job = await self.repository.get(id, lock=True)
        if not job or job.owner_id != owner:
            raise Rejected("not_found")
        if job.status in {
            "queued",
            "planning",
            "delivery_queued",
            "waiting_transfer",
        }:
            await self.repository.change(id, QueuedCancellation())
            return "cancelled"
        if job.status == "downloading":
            await self.repository.change(id, TransferCancellation())
            return "cancel_requested"
        raise Rejected("cannot_cancel")

    @transactional
    async def recover(self) -> list[str]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.repository.recover_expired(
            now, "delivering", AmbiguousDelivery()
        )
        await self.repository.recover_expired(
            now, "downloading", InterruptedTransfer()
        )
        pending = await self.repository.pending("queued", 20)
        return pending
