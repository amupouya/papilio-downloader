from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.billing.interfaces import QuotaExceeded, Quotas
from src.modules.delivery.interfaces import ITelegramReferences
from src.modules.downloads.app.coalescing import TransferCoalescing
from src.modules.downloads.app.publishers import (
    publish_admission,
    stage_admission,
)
from src.modules.downloads.domain.messages import member_id
from src.modules.downloads.domain.records import (
    JobRecord,
    PlaylistInput,
    Rejected,
)
from src.modules.downloads.interfaces import Jobs
from src.modules.messaging.outbox.public import IOutbox
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.sources.public import (
    canonical_download_url,
    media_options,
    source_platform,
    spotify_collection,
)


class Commands:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        max_bytes: int,
        sources: ISourceTransfers,
        outbox: IOutbox,
        config: Runtime | None = None,
        references: ITelegramReferences | None = None,
        coalescing: TransferCoalescing | None = None,
    ):
        self.repository, self.quotas, self.max_bytes = jobs, quotas, max_bytes
        self.sources, self.outbox = sources, outbox
        self.config, self.references = config, references
        self.coalescing = coalescing

    @transactional
    async def find_request(self, owner: int, key: str) -> JobRecord | None:
        # Acquire the admission gate before establishing a repeatable-read
        # snapshot, including nested playlist admissions.
        await self.repository.gate()
        return await self.repository.by_key(owner, key)

    @publish_admission
    @transactional
    @stage_admission
    async def admit_playlist(
        self,
        owner: int,
        key: str,
        playlist: PlaylistInput,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobRecord:
        if not 1 <= len(playlist.urls) <= 50:
            raise Rejected("playlist_empty")
        for url in playlist.urls:
            try:
                self.sources.validate(url)
            except ValueError:
                raise Rejected("unsafe_url") from None
        return await self._admit(
            owner, key, playlist.urls[0], status_message_id, playlist, profile
        )

    @publish_admission
    @transactional
    @stage_admission
    async def admit(
        self,
        owner: int,
        key: str,
        url: str,
        status_message_id: int | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobRecord:
        return await self._admit(
            owner, key, url, status_message_id, profile=profile
        )

    @publish_admission
    @transactional
    @stage_admission
    async def replay(
        self,
        owner: int,
        id: str,
        key: str,
        status_message_id: int | None = None,
    ) -> JobRecord:
        if owner <= 0:
            raise Rejected("not_found")
        await self.repository.gate()
        previous = await self.repository.by_key(owner, key)
        original = await self.repository.get(id)
        if (
            original is None
            or original.owner_id != owner
            or original.status != "completed"
            or original.receipt is None
            or original.receipt <= 0
        ):
            raise Rejected("not_found")
        if previous is not None:
            if (
                previous.profile != original.profile
                or canonical_download_url(previous.url)
                != canonical_download_url(original.url)
                or (
                    not spotify_collection(original.url)
                    and previous.playlist != original.playlist
                )
            ):
                raise Rejected("idempotency_conflict")
            return previous
        if spotify_collection(original.url) and original.parent_id is None:
            job = await self._admit(
                owner,
                key,
                original.url,
                status_message_id,
                profile=DownloadProfile(original.profile),
            )
            return job
        if original.playlist is not None:
            return await self.admit_playlist(
                owner,
                key,
                original.playlist,
                status_message_id,
                DownloadProfile(original.profile),
            )
        return await self._admit(
            owner,
            key,
            original.url,
            status_message_id,
            profile=DownloadProfile(original.profile),
        )

    async def _admit(
        self,
        owner: int,
        key: str,
        url: str,
        status_message_id: int | None,
        playlist: PlaylistInput | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> JobRecord:
        try:
            self.sources.validate(url)
        except ValueError:
            raise Rejected("unsafe_url") from None
        url = canonical_download_url(url)
        await self.repository.gate()
        previous = await self.repository.by_key(owner, key)
        if previous:
            if (
                previous.profile != profile.value
                or canonical_download_url(previous.url) != url
                or (
                    not spotify_collection(url)
                    and previous.playlist != playlist
                )
            ):
                raise Rejected("idempotency_conflict")
            return previous
        urls = playlist.urls if playlist is not None else (url,)
        if any(profile not in media_options(value).profiles for value in urls):
            raise Rejected("invalid_request")
        cached = False
        if (
            self.config
            and self.config.pipeline_enabled
            and self.references
            and playlist is None
        ):
            cached = await self.references.available(owner, url, profile.value)
        await self.repository.capacity(owner, telegram_ready=bool(cached))
        id = str(uuid4())
        collection = playlist is None and spotify_collection(url)
        try:
            if not collection:
                urls = playlist.urls if playlist is not None else (url,)
                if all(source_platform(value) == "spotify" for value in urls):
                    await self.quotas.reserve(
                        id, owner, self.max_bytes, exempt=True
                    )
                else:
                    await self.quotas.reserve(id, owner, self.max_bytes)
        except QuotaExceeded:
            raise Rejected("quota_exceeded") from None
        personal = bool(
            playlist
            and len(playlist.urls) > 1
            and self.config
            and self.config.fair_playlists_enabled
        )
        job = JobRecord(
            id,
            owner,
            url,
            "planning" if collection or personal else "queued",
            status_message_id=status_message_id,
            playlist=playlist,
            profile=profile.value,
            pipeline=bool(self.config and self.config.pipeline_enabled),
            telegram_ready=bool(cached),
            prepare_event_id=id,
            collection_kind="personal"
            if personal
            else "spotify"
            if collection
            else None,
        )
        if self.coalescing is not None:
            job = await self.coalescing.join(job)
        await self.repository.insert(job, key)
        return job

    @transactional
    async def cancel(self, owner: int, id: str) -> str:
        job = await self.repository.get(id)
        if job is not None and job.status == "planning":
            child = await self.repository.get(
                member_id(id, job.completed_items)
            )
            if (
                job.collection_kind == "personal"
                and child is not None
                and child.status == "completed"
            ):
                raise Rejected("cannot_cancel")
            if child is not None and child.status in {
                "queued",
                "downloading",
                "delivering",
                "delivery_queued",
                "waiting_transfer",
            }:
                result = await self.repository.cancel(child.id, owner)
                if result == "cancelled":
                    await self.quotas.settle(child.id, 0)
        result = await self.repository.cancel(id, owner)
        if (
            result == "cancelled"
            and job is not None
            and job.collection_kind == "personal"
        ):
            await self.quotas.settle(id, job.bytes)
        elif result == "cancelled" and (
            job is None or job.status != "planning"
        ):
            await self.quotas.settle(id, 0)
        return result
