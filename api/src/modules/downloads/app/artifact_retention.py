"""Decide artifact retention from authoritative download outcomes."""

from papilio.infra.db.tools.decorators import transactional

from src.modules.downloads.domain.records import JobRecord
from src.modules.downloads.interfaces import JobData
from src.modules.sources.public import source_platform
from src.modules.storage.domain.retention import ArtifactDisposition


def archive_candidate(job: JobRecord) -> bool:
    urls = job.playlist.urls if job.playlist is not None else (job.url,)
    # Classify the admitted input, never a resolved CDN or extractor hint.
    # Unknown short links stay temporary even when they lead to a known site.
    return bool(urls) and all(source_platform(url) is not None for url in urls)


class DownloadArtifactRetention:
    def __init__(self, jobs: JobData):
        self.jobs = jobs

    @transactional
    async def disposition(
        self, id: str | None, token: str
    ) -> ArtifactDisposition:
        job = (
            await self.jobs.get(id)
            if id is not None
            else await self.jobs.by_artifact_token(token)
        )
        if job is None and id is None:
            return ArtifactDisposition.RETAIN
        if job is not None and job.status == "delivery_unknown":
            return ArtifactDisposition.RETAIN
        if job is None or job.token != token:
            return ArtifactDisposition.REMOVE
        if job.status not in {"completed", "partial", "failed", "cancelled"}:
            return ArtifactDisposition.RETAIN
        if (
            job.status in {"completed", "partial"}
            and job.receipt is not None
            and job.receipt > 0
            and not job.telegram_ready
            and archive_candidate(job)
        ):
            return ArtifactDisposition.ARCHIVE
        return ArtifactDisposition.REMOVE
