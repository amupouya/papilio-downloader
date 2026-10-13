from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import (
    JobPage,
    JobView,
    SourceReport,
    SourceUsage,
    TransferProgress,
)
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import IReceiptOrigins
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.domain.reports import percentages
from src.modules.downloads.interfaces import JobData, Jobs
from src.modules.sources.interfaces import ISourceTransfers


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
            "direct",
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


def job_view(job: JobRecord) -> JobView:
    return JobView.model_validate(
        {
            "id": job.id,
            "status": job.status,
            "bytes": job.bytes,
            "error": job.error,
            "filename": job.filename,
            "source_url": job.source_url,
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
