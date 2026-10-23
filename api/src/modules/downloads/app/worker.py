import logging
from dataclasses import dataclass
from uuid import UUID, uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import (
    DeliveryRequest,
    ProgressNotice,
    TransferProgress,
)
from downloader_contracts.messaging import Message
from downloader_contracts.quality import DownloadProfile
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import (
    DeliveryEvidence,
    IDeliveryCommands,
    IOrderedDelivery,
)
from src.modules.downloads.app.cached import CachedDownloads
from src.modules.downloads.app.playlist_transfer import PlaylistTransfer
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.messages import (
    DOWNLOAD_GROUP,
    DOWNLOAD_KIND,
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
from src.modules.storage.domain.messages import archive_message
from src.modules.storage.interfaces import (
    CollectionMember,
    IArtifactArchive,
    IArtifactCleanup,
    ICollectionArtifacts,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FinishResult:
    changed: bool
    message: Message | None = None
    next_message: Message | None = None


def finish_message(result: FinishResult) -> Message | None:
    return result.message


def next_message(result: FinishResult) -> Message | None:
    return result.next_message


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
    ):
        self.data, self.inbox = data, inbox
        self.delivery_seconds, self.outbox = delivery_seconds, outbox
        self.archive = archive
        self.cache = cache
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
    async def _read(self, id: str) -> JobRecord | None:
        job = await self.jobs.get(id)
        return job

    async def _report(self, id: str) -> None:
        job = await self._read(id)
        if job is not None and job.status_message_id is not None:
            await self.delivery.progress(
                ProgressNotice(
                    owner_id=job.owner_id,
                    message_id=job.status_message_id,
                    job=job_view(job),
                )
            )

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

    @publish_message(next_message)
    @publish_message(finish_message)
    @transactional
    @stage_message(next_message)
    @stage_message(finish_message)
    async def _commit_finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
        consumed: int | None = None,
    ) -> FinishResult:
        changed = await self.jobs.finish(id, token, status, error, receipt)
        if changed and consumed is not None:
            await self.quotas.settle(id, consumed)
        message = (
            archive_message(id, token)
            if changed
            and status in {"completed", "partial"}
            and self.archive is not None
            and self.archive.enabled
            and self.outbox is not None
            else None
        )
        job = await self.jobs.get(id) if changed else None
        following = advance_message(job) if job is not None else None
        return FinishResult(changed, message, following)

    async def _finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
        consumed: int | None = None,
    ) -> bool:
        result = await self._commit_finish(
            id, token, status, error, receipt, consumed
        )
        return result.changed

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
        if self.outbox is not None and pending:
            await self.outbox.add(
                tuple(
                    Message(id, DOWNLOAD_GROUP, DOWNLOAD_KIND, id)
                    for id in pending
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

    def _archive_available(self) -> bool:
        return (
            self.archive is not None
            and self.archive.enabled
            and self.outbox is not None
        )

    async def process(self, id: str, token: str | None = None) -> None:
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
                await self._report(id)
            return updated

        try:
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
                if self.cache is not None
                else None
            )
            if cached is not None:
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
                        CollectionMember(m.archive_name, m.filename, m.bytes)
                        for m in file.members
                    ),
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
            changed = await self._finish(
                id,
                token,
                "cancelled" if code == "cancelled" else "failed",
                code,
                consumed=0,
            )
            await self.artifacts.remove(id, token)
            if changed:
                await self._report(id)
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
        await self._report(id)
        if members:
            assert self.ordered is not None

            async def acknowledge_item(
                request: DeliveryRequest, evidence: DeliveryEvidence
            ) -> bool:
                active = await self._ack_collection(request, evidence)
                await self._report(id)
                return active

            requests = tuple(
                DeliveryRequest(
                    id=UUID(prepared.id),
                    token=UUID(prepared.token),
                    owner_id=prepared.owner_id,
                    filename=member.filename,
                    bytes=member.bytes,
                    media=file.members[member.index].media or file.media,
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
            changed = await self._finish(
                id,
                token,
                status,
                error,
                evidence.confirmed.last_receipt,
                evidence.confirmed.bytes if sent or rejected else None,
            )
            if changed:
                await self._report(id)
                if (
                    status in {"completed", "partial"}
                    and not self._archive_available()
                ):
                    await self.artifacts.remove(id, token)
            if changed and rejected and status == "failed":
                await self.artifacts.remove(id, token)
            return

        evidence = await self.delivery.send(
            DeliveryRequest(
                id=UUID(prepared.id),
                token=UUID(prepared.token),
                owner_id=prepared.owner_id,
                filename=prepared.filename,
                bytes=prepared.bytes,
                source_url=prepared.source_url,
                media=file.media,
            )
        )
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
        changed = await self._finish(
            id, token, status, error_code, receipt if sent else None, consumed
        )
        if changed:
            await self._report(id)
            if error_code and prepared.status_message_id is None:
                await self.delivery.notice(prepared.owner_id, error_code)
        if changed and (
            known_failure or (sent and not self._archive_available())
        ):
            await self.artifacts.remove(id, token)
        logger.info("job=%s status=%s bytes=%d", id, status, size)
