from datetime import datetime, timedelta, timezone

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import TransferProgress
from downloader_contracts.media import MediaMetadata
from src.config.settings import Runtime
from src.modules.delivery.interfaces import ItemData
from src.modules.downloads.interfaces import JobData
from src.modules.sources.domain.artifacts import SourceFile, SourceMember
from src.modules.sources.interfaces import ISourceMetadata
from src.modules.storage.interfaces import IArtifactRestore, StoredMember


class CachedDownloads:
    """Reuse the requesting owner's confirmed media snapshot."""

    def __init__(
        self,
        jobs: JobData,
        items: ItemData,
        restore: IArtifactRestore,
        config: Runtime,
        metadata: ISourceMetadata | None = None,
    ):
        self.repository, self.items, self.restore = jobs, items, restore
        self.config = config
        self.metadata = metadata

    async def get_file(self, owner, id, token, url, progress):
        cached = await self.get(owner, id, token, url, progress)
        return cached[0] if cached is not None else None

    @transactional
    async def _candidates(self, owner, url, playlist, profile="auto"):
        values = []
        since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(
            seconds=self.config.artifact_cache_seconds
        )
        candidates = (
            await self.repository.cache_candidates(owner, url, since, profile)
            if profile != "auto"
            else await self.repository.cache_candidates(owner, url, since)
        )
        for job in candidates:
            if (
                job.filename.lower().endswith((".m3u8", ".mpd"))
                or job.profile != profile
                or job.owner_id != owner
                or job.url != url
                or job.status != "completed"
                or not job.receipt
                or job.receipt <= 0
            ):
                continue
            if (playlist is None) != (job.playlist is None):
                continue
            if playlist is not None and (
                job.playlist is None or job.playlist.urls != playlist.urls
            ):
                continue
            members = await self.items.by_job(job.id)
            if members and any(
                item.filename.lower().endswith((".m3u8", ".mpd"))
                or item.owner_id != owner
                or item.item_index != index
                or item.status != "sent"
                or not item.receipt
                or item.receipt <= 0
                for index, item in enumerate(members)
            ):
                continue
            if (
                job.total_items
                and job.total_items > 1
                and len(members) != job.total_items
            ):
                continue
            values.append((job, members))
        return values

    async def get(
        self, owner, id, token, url, progress, playlist=None, profile="auto"
    ):
        if self.config.artifact_cache_seconds == 0:
            return None
        for previous, items in await self._candidates(
            owner, url, playlist, profile
        ):
            sizes = (
                tuple(x.bytes for x in items) if items else (previous.bytes,)
            )
            total = sum(sizes)
            if not previous.token or total <= 0:
                continue

            async def checkpoint(size):
                return await progress(
                    TransferProgress(
                        bytes=size,
                        percent=min(99, int(size * 100 / total)),
                        basis="bytes",
                        total_items=len(sizes),
                    )
                )

            try:
                restored = await self.restore.restore(
                    previous.token, id, token, sizes, bool(items), checkpoint
                )
            except ValueError as error:
                if str(error) == "storage_unavailable":
                    return None
                raise
            if not restored:
                continue
            members = tuple(
                StoredMember(i, x.filename, x.bytes)
                for i, x in enumerate(items)
            )
            media = (
                MediaMetadata.model_validate(previous.media)
                if previous.media
                else None
            )
            needs_metadata = media is None or (
                media.provider == "spotify"
                and media.cover_jpeg is None
                and media.facts.get("cover_status") is None
            )
            if needs_metadata and self.metadata is not None and not items:
                media = await self.metadata.describe(url) or media
                if not await checkpoint(total):
                    raise ValueError("cancelled")
            file = SourceFile(
                total,
                playlist.title if playlist else previous.filename,
                previous.source_url,
                media=media,
                members=tuple(
                    SourceMember(
                        str(i),
                        x.filename,
                        x.bytes,
                        x.source_url,
                        MediaMetadata.model_validate(x.media)
                        if x.media
                        else None,
                    )
                    for i, x in enumerate(items)
                ),
            )
            return file, members
        return None
