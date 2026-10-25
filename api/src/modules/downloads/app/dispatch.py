"""Execute one durable delivery step without occupying a transfer worker."""

from dataclasses import dataclass
from uuid import UUID, uuid5

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import DeliveryRequest
from downloader_contracts.media import MediaMetadata
from downloader_contracts.messaging import Message
from downloader_contracts.quality import DownloadProfile
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.domain.evidence import DeliveryEvidence
from src.modules.delivery.domain.queued import delivery_event
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    IOrderedDelivery,
    IQueuedDelivery,
    ItemData,
)
from src.modules.downloads.app.completion import (
    DownloadCompletion,
    FinishResult,
)
from src.modules.downloads.domain.changes import DeliveryWaiting, PrepareRetry
from src.modules.downloads.domain.messages import PREPARE_GROUP, PREPARE_KIND
from src.modules.downloads.interfaces import JobData, Jobs
from src.modules.messaging.outbox.public import (
    IOutbox,
    publish_message,
    stage_message,
)
from src.modules.storage.interfaces import IArtifactArchive, IArtifactCleanup


@dataclass(frozen=True)
class DispatchCommit:
    followup: Message | None = None
    finish: FinishResult | None = None
    changed: bool = False
    cleanup: bool = False


def followup(result: DispatchCommit):
    return result.followup


def archive_message(result: DispatchCommit):
    return result.finish.message if result.finish else None


def parent_message(result: DispatchCommit):
    return result.finish.next_message if result.finish else None


def wake_message(result: DispatchCommit):
    return result.finish.wake_message if result.finish else None


class DownloadDelivery:
    def __init__(
        self,
        jobs: Jobs,
        data: JobData,
        queued: IQueuedDelivery,
        ordered: IOrderedDelivery,
        items: ItemData,
        quotas: Quotas,
        delivery: IDeliveryCommands,
        artifacts: IArtifactCleanup,
        archive: IArtifactArchive,
        outbox: IOutbox,
    ):
        self.jobs, self.data, self.queued, self.ordered = (
            jobs,
            data,
            queued,
            ordered,
        )
        self.items, self.quotas, self.delivery, self.artifacts = (
            items,
            quotas,
            delivery,
            artifacts,
        )
        self.archive, self.outbox = archive, outbox
        self.completion = DownloadCompletion(
            jobs, quotas, delivery, archive, outbox
        )

    @transactional
    async def _claim(
        self, event: Message, attempt: str
    ) -> DeliveryRequest | None:
        work = await self.queued.resolve(event.aggregate_id, lock=True)
        if (
            work is None
            or work.status != "queued"
            or delivery_event(work.id, work.cursor).id != event.id
        ):
            return None
        job = await self.jobs.get(work.job_id, lock=True)
        if job is None or job.token != work.artifact_token:
            raise ValueError("delivery_handoff_conflict")
        if job.status != "delivery_queued":
            if job.status in {
                "cancelled",
                "failed",
                "completed",
                "partial",
                "delivery_unknown",
            }:
                claimed = await self.queued.claim(work.id, attempt)
                if claimed is not None:
                    await self.queued.finish_item(work.id, attempt, "rejected")
            return None
        claimed = await self.queued.claim(work.id, attempt)
        if claimed is None:
            return None
        ready = await self.jobs.start_delivery(job.id, work.artifact_token)
        if ready is None:
            raise ValueError("delivery_handoff_conflict")
        index = work.cursor if work.item_count > 1 else -1
        ref = (work.references or {}).get(str(index)) or {}
        if work.item_count > 1:
            rows = await self.items.by_job(job.id)
            if len(rows) != work.item_count:
                raise ValueError("delivery_handoff_conflict")
            item = rows[work.cursor]
            request = DeliveryRequest(
                id=UUID(job.id),
                token=UUID(work.artifact_token),
                owner_id=job.owner_id,
                profile=DownloadProfile(job.profile),
                public_cache=work.public_cache,
                cache_url=job.url if job.playlist is None else None,
                telegram_file_id=ref.get("file_id"),
                sha256=ref.get("sha256"),
                filename=item.filename,
                bytes=item.bytes,
                item_index=item.item_index,
                total_items=item.total_items,
                source_url=item.source_url,
                origin_url=item.origin_url,
                media=MediaMetadata.model_validate(item.media)
                if item.media
                else None,
            )
            _, claimed_item = await self.ordered.claim(request)
            if not claimed_item:
                raise ValueError("delivery_handoff_conflict")
        else:
            request = DeliveryRequest(
                id=UUID(job.id),
                token=UUID(work.artifact_token),
                owner_id=job.owner_id,
                profile=DownloadProfile(job.profile),
                public_cache=work.public_cache,
                cache_url=job.url if job.playlist is None else None,
                telegram_file_id=ref.get("file_id"),
                sha256=ref.get("sha256"),
                filename=job.filename,
                bytes=job.bytes,
                source_url=job.source_url,
                origin_url=job.url,
                media=MediaMetadata.model_validate(job.media)
                if job.media
                else None,
            )
        return request

    @publish_message(wake_message)
    @publish_message(parent_message)
    @publish_message(archive_message)
    @publish_message(followup)
    @transactional
    @stage_message(followup)
    async def _record(
        self,
        event: Message,
        attempt: str,
        request: DeliveryRequest,
        evidence: DeliveryEvidence,
    ) -> DispatchCommit:
        work = await self.queued.resolve(event.aggregate_id, lock=True)
        if (
            work is None
            or work.attempt_token != attempt
            or work.status != "sending"
        ):
            return DispatchCommit()
        if evidence.cache_miss and work.item_count == 1:
            await self.queued.finish_item(work.id, attempt, "rejected")
            retry_id = str(
                uuid5(UUID(work.artifact_token), "expired-file-reference")
            )
            await self.data.change(
                work.job_id,
                PrepareRetry(
                    prepare_event_id=retry_id,
                    error="telegram_reference_expired",
                ),
            )
            return DispatchCommit(
                Message(retry_id, PREPARE_GROUP, PREPARE_KIND, retry_id),
                changed=True,
            )
        next_event = await self.queued.finish_item(
            work.id, attempt, evidence.outcome
        )
        confirmed = None
        if work.item_count > 1:
            await self.ordered.record(request, evidence)
            confirmed = await self.ordered.confirmed(work.job_id)
            await self.quotas.record_delivery(work.job_id, confirmed.bytes)
            await self.jobs.delivery_progress(
                work.job_id, work.artifact_token, confirmed.sent_items
            )
        if next_event is not None:
            await self.data.change(
                work.job_id,
                DeliveryWaiting(telegram_ready=bool(work.references)),
            )
            return DispatchCommit(next_event, changed=True)
        sent = evidence.outcome == "sent"
        rejected = evidence.outcome == "rejected"
        status = (
            "completed"
            if sent
            else "partial"
            if rejected and confirmed and confirmed.sent_items
            else "failed"
            if rejected
            else "delivery_unknown"
        )
        error = (
            None
            if sent
            else "collection_delivery_failed"
            if rejected and confirmed
            else "delivery_failed"
            if rejected
            else "collection_delivery_unknown"
            if confirmed
            else "delivery_unknown"
        )
        consumed = (
            (confirmed.bytes if confirmed else request.bytes)
            if sent
            else (confirmed.bytes if confirmed else 0)
            if rejected
            else None
        )
        receipt = confirmed.last_receipt if confirmed else evidence.receipt
        result = await self.completion.complete(
            work.job_id,
            work.artifact_token,
            status,
            error,
            receipt,
            consumed,
            archive_local=not work.references,
        )
        cleanup = (
            rejected
            and status == "failed"
            or sent
            and not self.archive.enabled
        )
        return DispatchCommit(
            finish=result, changed=result.changed, cleanup=bool(cleanup)
        )

    async def dispatch(self, event: Message, attempt: str) -> None:
        request = await self._claim(event, attempt)
        if request is None:
            return
        evidence = await self.delivery.send(request)
        result = await self._record(event, attempt, request, evidence)
        if result.changed:
            await self.completion.report(str(request.id))
        if result.cleanup:
            await self.artifacts.remove(str(request.id), str(request.token))
