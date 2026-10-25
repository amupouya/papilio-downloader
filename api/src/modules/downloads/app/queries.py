from uuid import UUID

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import (
    JobPage,
    JobView,
    LibraryItem,
    LibraryPage,
    SourceReport,
    SourceUsage,
    TransferProgress,
)
from downloader_contracts.playlists import PlaylistMemberView
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import IReceiptOrigins
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.domain.reports import percentages
from src.modules.downloads.interfaces import JobData, Jobs
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.sources.public import spotify_collection


class DownloadQueries:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        data: JobData | None = None,
        sources: ISourceTransfers | None = None,
        origins: IReceiptOrigins | None = None,
    ):
        self.repository, self.quotas = jobs, quotas
        self.data, self.sources = data, sources
        self.origins = origins

    @transactional
    async def playlist_members(
        self, owner: int, urls: tuple[str, ...]
    ) -> list[PlaylistMemberView]:
        if owner <= 0 or len(urls) > 50:
            raise Rejected("not_found")
        if self.data is None:
            raise RuntimeError("Library data is not configured")
        records = await self.data.library_members(owner, urls)
        return [
            PlaylistMemberView(
                url=record.url,
                item_id=UUID(record.id),
                filename=record.filename,
                title=record.media.get("title") if record.media else None,
            )
            for record in records
            if record.owner_id == owner
            and record.url in urls
            and record.status == "completed"
            and record.receipt
            and record.receipt > 0
        ]

    @transactional
    async def media(self, owner: int, id: str, index: int) -> dict | None:
        job = await self.get(owner, id)
        if index == -1:
            return job.media
        if self.origins is None:
            return None
        return await self.origins.media(owner, id, index)

    @transactional
    async def source_report(self, owner: int) -> SourceReport:
        if owner <= 0:
            raise Rejected("not_found")
        if self.data is None or self.sources is None:
            raise RuntimeError("Report ports are not configured")
        rows = await self.data.delivered_sources(owner)
        names = (
            "youtube",
            "instagram",
            "twitter",
            "pinterest",
            "soundcloud",
            "spotify",
            "tiktok",
            "radiojavan",
            "other",
        )
        counts: dict[str, int] = dict.fromkeys(names, 0)
        for row in rows:
            counts[self.sources.source(row.url)] += row.files
        if self.origins is not None:
            for origin in await self.origins.origins(owner):
                counts[self.sources.source(origin.url)] += origin.files
        values = tuple(counts.values())
        shares = percentages(values)
        return SourceReport(
            total_files=sum(values),
            sources=[
                SourceUsage.model_validate(
                    {"source": name, "files": count, "percent_tenths": share}
                )
                for name, count, share in zip(
                    names, values, shares, strict=True
                )
            ],
        )

    @transactional
    async def get(self, owner: int, id: str) -> JobRecord:
        job = await self.repository.get(id)
        if job is None or job.owner_id != owner:
            raise Rejected("not_found")
        return job

    @transactional
    async def jobs(self, owner: int) -> list[JobRecord]:
        records = await self.repository.by_owner(owner)
        return records

    @transactional
    async def page(self, owner: int, offset: int) -> JobPage:
        records = await self.repository.by_owner(
            owner, offset=offset, limit=11
        )
        return JobPage(
            items=[job_view(job) for job in records[:10]],
            offset=offset,
            has_more=len(records) > 10,
        )

    @transactional
    async def usage(self, owner: int) -> dict[str, int]:
        result = await self.quotas.usage(owner)
        return result

    @transactional
    async def library(
        self, owner: int, term: str = "", offset: int = 0
    ) -> LibraryPage:
        if owner <= 0:
            raise Rejected("not_found")
        if self.data is None:
            raise RuntimeError("Library data is not configured")
        normalized = " ".join(term.split())[:80]
        records = await self.data.library(owner, normalized, offset, 11)
        return LibraryPage(
            items=[
                LibraryItem(
                    id=UUID(record.id),
                    filename=record.playlist.title
                    if record.playlist is not None
                    else record.filename,
                    bytes=record.bytes,
                    is_collection=record.playlist is not None,
                )
                for record in records[:10]
            ],
            offset=offset,
            has_more=len(records) > 10,
        )

    @transactional
    async def known_member_urls(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]:
        if owner <= 0:
            raise Rejected("not_found")
        if self.data is None or self.origins is None:
            raise RuntimeError("Member receipt ports are not configured")
        job_urls = await self.data.known_member_urls(owner, urls)
        delivery_urls = await self.origins.known_origins(owner, urls)
        known = set(job_urls) | set(delivery_urls)
        return tuple(url for url in urls if url in known)

    @transactional
    async def retry_members(self, owner: int, job_id: str) -> tuple[str, ...]:
        job = await self.get(owner, job_id)
        if job.playlist is None or job.status not in {"failed", "partial"}:
            raise Rejected("playlist_retry_not_available")
        if self.origins is None:
            raise RuntimeError("Delivery receipt port is not configured")
        if job.collection_kind == "personal" and self.data is not None:
            urls = await self.data.retryable_children(owner, job_id)
            if urls:
                return urls
        urls = await self.origins.retryable_origins(owner, job_id)
        selected = tuple(url for url in urls if url in job.playlist.urls)
        if selected:
            return selected
        if job.status == "failed":
            return job.playlist.urls
        raise Rejected("playlist_retry_not_available")


def job_view(job: JobRecord) -> JobView:
    return JobView.model_validate(
        {
            "id": job.id,
            "status": job.status,
            "profile": job.profile,
            "bytes": job.bytes,
            "error": job.error,
            "filename": job.filename,
            "source_url": job.source_url,
            "is_collection": job.playlist is not None
            and not spotify_collection(job.url),
            "status_message_id": job.status_message_id,
            "cancel_requested": job.cancel_requested,
            "sent_items": job.sent_items,
            "progress": TransferProgress.model_validate(
                {
                    "bytes": job.bytes,
                    "percent": job.progress_percent,
                    "basis": job.progress_basis,
                    "completed_items": job.completed_items,
                    "total_items": job.total_items,
                }
            ),
        }
    )
