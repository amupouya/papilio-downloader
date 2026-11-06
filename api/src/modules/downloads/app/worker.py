import logging
from contextlib import nullcontext
from uuid import UUID, uuid4, uuid5

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import (
    DeliveryRequest,
    TransferProgress,
)
from downloader_contracts.messaging import Message
from downloader_contracts.quality import DownloadProfile
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import (
    DeliveryEvidence,
    IDeliveryCommands,
    IOrderedDelivery,
    IQueuedDelivery,
    ITelegramReferences,
)
from src.modules.delivery.public import TelegramArtifact
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.app.completion import DownloadCompletion
from src.modules.downloads.app.delivery_requests import (
    cached_artifacts,
    delivery_requests,
)
from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
from src.modules.downloads.app.publishers import (
    admitted_message,
    message_result,
)
from src.modules.downloads.domain.changes import (
    DeliveryWaiting,
    PrepareRetry,
    ReferenceRetry,
)
from src.modules.downloads.domain.messages import (
    DOWNLOAD_GROUP,
    PREPARE_GROUP,
    PREPARE_KIND,
    advance_message,
)
from src.modules.downloads.domain.records import JobRecord
from src.modules.downloads.interfaces import JobData, Jobs
from src.modules.messaging.inbox.public import IInbox
from src.modules.messaging.outbox.public import (
    IOutbox,
    publish_message,
    stage_message,
)
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.storage.interfaces import (
    CollectionMember,
    IArtifactActivity,
    IArtifactArchive,
    IArtifactCleanup,
    ICollectionArtifacts,
)

logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        transfer: ISourceTransfers,
        delivery: IDeliveryCommands,
        artifacts: IArtifactCleanup,
        collections: ICollectionArtifacts | None = None,
        ordered: IOrderedDelivery | None = None,
        playlist_transfer: PlaylistTransfer | None = None,
        data: JobData | None = None,
        inbox: IInbox | None = None,
        delivery_seconds: int = 130,
        outbox: IOutbox | None = None,
        archive: IArtifactArchive | None = None,
        cache: CachedDownloads | None = None,
        references: ITelegramReferences | None = None,
        queued: IQueuedDelivery | None = None,
        activity: IArtifactActivity | None = None,
    ):
        self.data, self.inbox = data, inbox
        self.delivery_seconds, self.outbox = delivery_seconds, outbox
        self.archive = archive
        self.completion = DownloadCompletion(
            jobs, quotas, delivery, archive, outbox
        )
        self.cache = cache
        self.references = references
        self.queued = queued
        self.activity = activity
        self.collections, self.ordered = collections, ordered
        self.playlist_transfer = playlist_transfer
        self.jobs, self.quotas = jobs, quotas
        self.transfer, self.delivery, self.artifacts = (
            transfer,
            delivery,
            artifacts,
        )

    @transactional
    async def _claim(self, id: str, token: str) -> JobRecord | None:
        job = await self.jobs.claim(id, token)
        return job

    @transactional
    async def _progress(
        self,
        id: str,
        token: str,
        size: int,
        snapshot: TransferProgress | None = None,
    ) -> bool:
        updated = await self.jobs.progress(id, token, size, snapshot)
        return updated

    @transactional
    async def _prepare(
        self,
        id: str,
        token: str,
        size: int,
        filename: str,
        source_url: str | None = None,
        media: dict | None = None,
    ) -> JobRecord | None:
        if await self.jobs.delivering(
            id, token, size, filename, source_url, media
        ):
            if self.inbox is not None:
                await self.inbox.extend(
                    id, DOWNLOAD_GROUP, token, self.delivery_seconds + 60
                )
            job = await self.jobs.get(id)
            return job
        if await self.jobs.finish(id, token, "cancelled", "cancelled"):
            await self.quotas.settle(id, 0)
        return None

    @transactional
    async def _ack_collection(
        self, request: DeliveryRequest, evidence: DeliveryEvidence
    ) -> bool:
        assert self.ordered is not None
        await self.ordered.record(request, evidence)
        confirmed = await self.ordered.confirmed(str(request.id))
        await self.quotas.record_delivery(str(request.id), confirmed.bytes)
        active = await self.jobs.delivery_progress(
            str(request.id), str(request.token), confirmed.sent_items
        )
        if active and self.inbox is not None:
            await self.inbox.extend(
                str(request.id),
                DOWNLOAD_GROUP,
                str(request.token),
                self.delivery_seconds + 60,
            )
        return active

    @publish_message(message_result)
    @transactional
    @stage_message(message_result)
    async def _handoff(
        self, id, token, size, filename, file, members, references
    ):
        if self.queued is None or self.data is None:
            raise RuntimeError("Delivery queue port is missing")
        job = await self._prepare(
            id,
            token,
            size,
            filename,
            file.source_url,
            file.media.model_dump(mode="json") if file.media else None,
        )
        if job is None:
            return None
        requests = delivery_requests(job, file, members, references)
        if members:
            if self.ordered is None:
                raise RuntimeError("Ordered receipt port is missing")
            await self.ordered.prepare(requests)
        refs = {
            str(r.item_index if r.item_index is not None else -1): {
                "file_id": r.telegram_file_id,
                "sha256": r.sha256,
            }
            for r in requests
            if r.telegram_file_id
        }
        await self.data.change(id, DeliveryWaiting(telegram_ready=bool(refs)))
        message = await self.queued.stage(
            id, token, len(requests), refs or None, public_cache=file.public
        )
        return message

    @publish_message(message_result)
    @transactional
    @stage_message(message_result)
    async def _defer_source(self, id: str, token: str):
        if self.data is None:
            raise RuntimeError("Download data port is missing")
        job = await self.jobs.get(id, lock=True)
        if job is None or job.token != token or job.status != "downloading":
            return None
        event_id = str(uuid5(UUID(token), "source-needed"))
        await self.data.change(id, PrepareRetry(prepare_event_id=event_id))
        return Message(event_id, PREPARE_GROUP, PREPARE_KIND, event_id)

    @transactional
    async def _retry_reference(self, id: str, token: str) -> None:
        if self.data is None:
            raise RuntimeError("Download data port is missing")
        job = await self.jobs.get(id, lock=True)
        if (
            job is not None
            and job.token == token
            and job.status == "delivering"
        ):
            await self.data.change(id, ReferenceRetry())

    @transactional
    async def pending(self) -> list[str]:
        pending = await self.jobs.recover()
        if self.outbox is not None and self.data is not None:
            settled = await self.data.collection_settlements(20)
            messages = tuple(
                message
                for job in settled
                if (message := advance_message(job)) is not None
            )
            if messages:
                await self.outbox.add(messages)
        if self.outbox is not None and self.data is not None and pending:
            records = await self.data.by_ids(tuple(pending))
            await self.outbox.add(
                tuple(
                    message
                    for job in records
                    if (message := admitted_message(job)) is not None
                )
            )
        return pending

    @transactional
    async def _protected_artifacts(self) -> tuple[str, ...]:
        if self.data is None:
            raise RuntimeError("Artifact lifecycle port is not configured")
        protected = await self.data.protected_artifacts()
        return protected

    async def clean_artifacts(self) -> int:
        protected = await self._protected_artifacts()
        removed = await self.artifacts.sweep(
            protected,
            preserve_media=(self.archive is not None and self.archive.enabled),
        )
        return removed

    @transactional
    async def _verify_parent_budget(self, job: JobRecord, size: int) -> None:
        if job.parent_id is None:
            return
        parent = await self.jobs.get(job.parent_id, lock=True)
        if parent is None or parent.owner_id != job.owner_id:
            raise ValueError("transfer_failed")
        if parent.collection_kind == "personal":
            available = await self.quotas.remaining_reservation(parent.id)
            if size > available:
                raise ValueError("too_large")

    async def process(
        self,
        id: str,
        token: str | None = None,
        *,
        queued_delivery: bool = False,
        fast_only: bool = False,
    ) -> Message | None:
        token = token or str(uuid4())
        job = await self._claim(id, token)
        if not job:
            return

        async def progress(snapshot: TransferProgress | int) -> bool:
            report = (
                snapshot
                if isinstance(snapshot, TransferProgress)
                else TransferProgress(bytes=snapshot)
            )
            updated = await self._progress(id, token, report.bytes, report)
            if updated:
                await self.completion.report(id)
            return updated

        references: tuple[TelegramArtifact, ...] = ()
        try:
            lease = (
                self.activity.hold(id, token)
                if self.activity is not None
                else nullcontext()
            )
            async with lease:
                if (
                    self.references is not None
                    and job.playlist is None
                    and job.error != "telegram_reference_expired"
                ):
                    references = await self.references.find(
                        job.owner_id, job.url, job.profile
                    )
                if fast_only and not references:
                    message = await self._defer_source(id, token)
                    return message
                members = ()
                cached = (
                    await self.cache.get(
                        job.owner_id,
                        id,
                        token,
                        job.url,
                        progress,
                        job.playlist,
                        **(
                            {"profile": DownloadProfile(job.profile)}
                            if job.profile != "auto"
                            else {}
                        ),
                    )
                    if self.cache is not None and not references
                    else None
                )
                if references:
                    file, members = cached_artifacts(references)
                elif cached is not None:
                    file, members = cached
                elif job.playlist is not None:
                    if self.playlist_transfer is None:
                        raise ValueError("transfer_failed")
                    if job.profile != "auto":
                        file, members = await self.playlist_transfer.download(
                            id,
                            token,
                            job.playlist,
                            progress,
                            owner_id=job.owner_id
                            if self.cache is not None
                            else None,
                            profile=DownloadProfile(job.profile),
                        )
                    elif self.cache is not None:
                        file, members = await self.playlist_transfer.download(
                            id,
                            token,
                            job.playlist,
                            progress,
                            owner_id=job.owner_id,
                        )
                    else:
                        file, members = await self.playlist_transfer.download(
                            id, token, job.playlist, progress
                        )
                else:
                    file = await self.transfer.download(
                        id,
                        token,
                        job.url,
                        progress,
                        **(
                            {"profile": DownloadProfile(job.profile)}
                            if job.profile != "auto"
                            else {}
                        ),
                    )
                if file.members and not members:
                    if self.collections is None or self.ordered is None:
                        raise ValueError("transfer_failed")
                    members = await self.collections.materialize(
                        id,
                        token,
                        file.bytes,
                        tuple(
                            CollectionMember(
                                m.archive_name, m.filename, m.bytes
                            )
                            for m in file.members
                        ),
                    )
                await self._verify_parent_budget(
                    job,
                    sum(m.bytes for m in members) if members else file.bytes,
                )
        except (ValueError, OSError) as error:
            allowed = {
                "unsafe_url",
                "transfer_failed",
                "source_unavailable",
                "direct_link_required",
                "too_large",
                "incomplete_file",
                "too_many_redirects",
                "cancelled",
                "storage_full",
                "login_required",
                "unsupported_source",
                "collection_unsupported",
                "spotify_unavailable",
                "matching_track_unavailable",
                "source_auth_unavailable",
                "source_engine_unavailable",
                "incomplete_catalogue",
                "nested_playlist_unsupported",
                "playlist_media_required",
            }
            code = str(error) if str(error) in allowed else "transfer_failed"
            changed = await self.completion.finish(
                id,
                token,
                "cancelled" if code == "cancelled" else "failed",
                code,
                consumed=0,
            )
            await self.artifacts.remove(id, token)
            if changed:
                await self.completion.report(id)
                if job.status_message_id is None:
                    await self.delivery.notice(job.owner_id, code)
            return

        size = sum(m.bytes for m in members) if members else file.bytes
        filename = (
            (
                job.playlist.title
                if job.playlist is not None
                else f"مجموعهٔ {len(members)} فایل"
            )
            if members
            else file.filename
        )
        if queued_delivery:
            message = await self._handoff(
                id, token, size, filename, file, members, references
            )
            await self.completion.report(id)
            return message
        prepared = await self._prepare(
            id,
            token,
            size,
            filename,
            file.source_url,
            file.media.model_dump(mode="json") if file.media else None,
        )
        if not prepared:
            await self.artifacts.remove(id, token)
            return
        if prepared.token is None:
            raise ValueError("Missing delivery token")
        await self.completion.report(id)
        if members:
            assert self.ordered is not None

            async def acknowledge_item(
                request: DeliveryRequest, evidence: DeliveryEvidence
            ) -> bool:
                active = await self._ack_collection(request, evidence)
                await self.completion.report(id)
                return active

            requests = tuple(
                DeliveryRequest(
                    id=UUID(prepared.id),
                    token=UUID(prepared.token),
                    owner_id=prepared.owner_id,
                    filename=member.filename,
                    bytes=member.bytes,
                    media=file.members[member.index].media or file.media,
                    telegram_file_id=references[member.index].file_id
                    if references
                    else None,
                    sha256=references[member.index].sha256
                    if references
                    else None,
                    cache_url=job.url if job.playlist is None else None,
                    profile=DownloadProfile(job.profile),
                    public_cache=file.public,
                    item_index=member.index,
                    total_items=len(members),
                    origin_url=job.playlist.urls[member.index]
                    if job.playlist is not None
                    else None,
                    source_url=(
                        file.members[member.index].source_url
                        or file.source_url
                    ),
                )
                for member in members
            )
            lease = (
                self.activity.hold(id, token)
                if self.activity is not None
                else nullcontext()
            )
            async with lease:
                evidence = await self.ordered.send_collection(
                    requests, acknowledge_item
                )
            sent = evidence.outcome == "sent"
            rejected = evidence.outcome == "rejected"
            status = (
                "completed"
                if sent
                else "partial"
                if rejected and evidence.confirmed.sent_items
                else "failed"
                if rejected
                else "delivery_unknown"
            )
            error = (
                None
                if sent
                else "collection_delivery_failed"
                if rejected
                else "collection_delivery_unknown"
            )
            result = await self.completion.complete(
                id,
                token,
                status,
                error,
                evidence.confirmed.last_receipt,
                evidence.confirmed.bytes if sent or rejected else None,
                archive_local=not references,
            )
            if result.changed:
                await self.completion.report(id)
            if result.cleanup:
                await self.artifacts.remove(id, token)
            return

        lease = (
            self.activity.hold(id, token)
            if self.activity is not None
            else nullcontext()
        )
        async with lease:
            evidence = await self.delivery.send(
                DeliveryRequest(
                    id=UUID(prepared.id),
                    token=UUID(prepared.token),
                    owner_id=prepared.owner_id,
                    filename=prepared.filename,
                    bytes=prepared.bytes,
                    source_url=prepared.source_url,
                    media=file.media,
                    telegram_file_id=references[0].file_id
                    if references
                    else None,
                    sha256=references[0].sha256 if references else None,
                    cache_url=job.url if job.playlist is None else None,
                    profile=DownloadProfile(job.profile),
                    public_cache=file.public,
                )
            )
        if references and evidence.cache_miss:
            await self._retry_reference(id, token)
            return
        receipt = evidence.receipt
        sent = evidence.outcome == "sent"
        known_failure = evidence.outcome == "rejected"
        status = (
            "completed"
            if sent
            else "failed"
            if known_failure
            else "delivery_unknown"
        )
        error_code = (
            None
            if sent
            else "delivery_failed"
            if known_failure
            else "delivery_unknown"
        )
        consumed = size if sent else 0 if known_failure else None
        result = await self.completion.complete(
            id,
            token,
            status,
            error_code,
            receipt if sent else None,
            consumed,
            archive_local=not references,
        )
        if result.changed:
            await self.completion.report(id)
            if error_code and prepared.status_message_id is None:
                await self.delivery.notice(prepared.owner_id, error_code)
        if result.cleanup:
            await self.artifacts.remove(id, token)
        logger.info("job=%s status=%s bytes=%d", id, status, size)
