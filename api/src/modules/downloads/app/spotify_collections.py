"""Durable member advancement for Spotify and personal collections."""

from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import ProgressNotice
from downloader_contracts.messaging import Message
from src.config.settings import Runtime
from src.modules.billing.interfaces import QuotaExceeded, Quotas
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    ITelegramReferences,
)
from src.modules.downloads.app.coalescing import TransferCoalescing
from src.modules.downloads.app.publishers import admitted_message
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.changes import (
    SpotifyCollectionChange,
    SpotifyCollectionSnapshot,
)
from src.modules.downloads.domain.messages import (
    COLLECTION_GROUP,
    COLLECTION_KIND,
    PERSONAL_GROUP,
    PERSONAL_KIND,
    advance_message,
    member_id,
)
from src.modules.downloads.domain.records import JobRecord, PlaylistInput
from src.modules.downloads.interfaces import JobData
from src.modules.messaging.outbox.public import (
    IOutbox,
    publish_message,
    stage_message,
)
from src.modules.sources.interfaces import ISourceCatalogue


def selected_message(message: Message | None) -> Message | None:
    return message


class SpotifyCollections:
    member_id = staticmethod(member_id)

    def __init__(
        self,
        repository: JobData,
        catalogue: ISourceCatalogue,
        quotas: Quotas,
        outbox: IOutbox,
        config: Runtime,
        delivery: IDeliveryCommands,
        references: ITelegramReferences,
        coalescing: TransferCoalescing,
    ):
        self.repository, self.catalogue = repository, catalogue
        self.quotas, self.outbox, self.config = quotas, outbox, config
        self.delivery = delivery
        self.references = references
        self.coalescing = coalescing

    @transactional
    async def _read(self, id: str) -> JobRecord | None:
        root = await self.repository.get(id)
        return root

    @transactional
    async def _cached_snapshot(self, root: JobRecord) -> PlaylistInput | None:
        if self.config.artifact_cache_seconds == 0:
            return None
        since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(
            seconds=self.config.artifact_cache_seconds
        )
        previous = await self.repository.completed_collection(
            root.owner_id, root.url, since
        )
        if (
            previous is None
            or previous.playlist is None
            or previous.owner_id != root.owner_id
            or previous.url != root.url
            or previous.status != "completed"
            or not previous.receipt
            or previous.receipt <= 0
            or len(previous.playlist.urls) != previous.total_items
            or previous.sent_items != previous.total_items
        ):
            return None
        return PlaylistInput(
            root.id, previous.playlist.title, 1, previous.playlist.urls
        )

    async def advance(self, id: str) -> None:
        message = await self.outbox.get(id)
        if message is None or (message.group, message.kind) not in {
            (COLLECTION_GROUP, COLLECTION_KIND),
            (PERSONAL_GROUP, PERSONAL_KIND),
        }:
            raise ValueError("invalid_collection_message")
        root = await self._read(message.aggregate_id)
        if root is not None and root.parent_id is not None:
            root = await self._read(root.parent_id)
        if root is None:
            raise ValueError("collection_not_found")
        if root.status != "planning":
            return
        snapshot = None
        error = None
        if root.playlist is None:
            snapshot = await self._cached_snapshot(root)
        if root.playlist is None and snapshot is None:
            try:
                catalogue = await self.catalogue.collection(root.url)
                snapshot = PlaylistInput(
                    root.id,
                    catalogue.title,
                    1,
                    tuple(track.url for track in catalogue.tracks),
                )
            except ValueError as failure:
                error = (
                    str(failure)
                    if str(failure)
                    in {
                        "spotify_unavailable",
                        "incomplete_catalogue",
                        "unsafe_url",
                    }
                    else "source_unavailable"
                )
        await self._step(message, root.id, snapshot, error)
        current = await self._read(root.id)
        if current is not None and current.status_message_id is not None:
            await self.delivery.progress(
                ProgressNotice(
                    owner_id=current.owner_id,
                    message_id=current.status_message_id,
                    job=job_view(current),
                )
            )

    @publish_message(selected_message)
    @transactional
    @stage_message(selected_message)
    async def _step(
        self,
        message: Message,
        root_id: str,
        snapshot: PlaylistInput | None,
        error: str | None,
    ) -> Message | None:
        # Lock admission before establishing the transaction read snapshot.
        await self.repository.gate()
        root = await self.repository.get(root_id, lock=True)
        if root is None or root.status != "planning":
            return None
        playlist = root.playlist
        if playlist is None:
            if error or snapshot is None or not snapshot.urls:
                await self._change(
                    root, None, "failed", error or "incomplete_catalogue"
                )
                return None
            playlist = snapshot
        index, sent, size, receipt = (
            root.completed_items,
            root.sent_items,
            root.bytes,
            root.receipt,
        )
        child = await self.repository.get(member_id(root.id, index), lock=True)
        if child is not None:
            expected = advance_message(child)
            if message.id == root.id:
                # The initial plan already committed its child and envelope.
                return None
            if expected is None or message.id != expected.id:
                return None
            if child.status in {
                "queued",
                "downloading",
                "delivering",
                "delivery_queued",
                "waiting_transfer",
            }:
                raise RuntimeError("collection_member_unfinished")
            if child.status == "delivery_unknown":
                await self._change(
                    root,
                    playlist,
                    "delivery_unknown",
                    "collection_delivery_unknown",
                )
                return None
            if child.status == "completed":
                if child.receipt is None or child.receipt <= 0:
                    raise RuntimeError("collection_member_missing_receipt")
                sent += 1
                size += child.bytes
                receipt = child.receipt
            index += 1
        elif message.id != root.id:
            raise RuntimeError("collection_member_missing")
        total = len(playlist.urls)
        if index == total:
            status = (
                "completed"
                if sent == total
                else "partial"
                if sent
                else "failed"
            )
            await self._change(
                root,
                playlist,
                status,
                None if sent == total else "collection_download_failed",
                index,
                sent,
                size,
                receipt,
            )
            return None
        id = member_id(root.id, index)
        try:
            await self.quotas.reserve(
                id, root.owner_id, self.config.max_bytes, exempt=True
            )
        except QuotaExceeded:
            await self._change(
                root,
                playlist,
                "partial" if sent else "failed",
                "quota_exceeded",
                index,
                sent,
                size,
                receipt,
            )
            return None
        child = JobRecord(
            id,
            root.owner_id,
            playlist.urls[index],
            "queued",
            parent_id=root.id,
            profile=root.profile,
            parent_position=index,
            pipeline=root.pipeline,
            prepare_event_id=id,
            collection_kind=root.collection_kind,
            telegram_ready=root.pipeline
            and await self.references.available(
                root.owner_id, playlist.urls[index], root.profile
            ),
        )
        child = await self.coalescing.join(child)
        await self.repository.insert(
            child, "spotify:" + root.id + ":" + str(index)
        )
        await self._change(
            root, playlist, "planning", None, index, sent, size, receipt
        )
        return admitted_message(child)

    async def _change(
        self,
        root: JobRecord,
        playlist: PlaylistInput | None,
        status: str,
        error: str | None,
        index: int | None = None,
        sent: int | None = None,
        size: int | None = None,
        receipt: int | None = None,
    ) -> None:
        completed = root.completed_items if index is None else index
        total = len(playlist.urls) if playlist else None
        change = SpotifyCollectionChange(
            status=status,
            bytes=root.bytes if size is None else size,
            filename=playlist.title[:120] if playlist else root.filename,
            completed_items=completed,
            sent_items=root.sent_items if sent is None else sent,
            total_items=total,
            progress_percent=int(100 * completed / total) if total else None,
            error=error,
            receipt=receipt,
        )
        if root.playlist is None and playlist is not None:
            change = SpotifyCollectionSnapshot.model_validate(
                {**change.model_dump(), "playlist": asdict(playlist)}
            )
        await self.repository.change(root.id, change)
        if root.collection_kind == "personal":
            delivered = root.bytes if size is None else size
            await self.quotas.record_delivery(root.id, delivered)
            if status in {"completed", "partial", "failed", "cancelled"}:
                await self.quotas.settle(root.id, delivered)
