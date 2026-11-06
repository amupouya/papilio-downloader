from dataclasses import dataclass, replace

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import ProgressNotice
from downloader_contracts.messaging import Message
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import IDeliveryCommands
from src.modules.downloads.app.artifact_retention import archive_candidate
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.messages import (
    advance_message,
    coalesce_message,
)
from src.modules.downloads.interfaces import Jobs
from src.modules.messaging.outbox.public import (
    IOutbox,
    publish_message,
    stage_message,
)
from src.modules.storage.domain.messages import archive_message
from src.modules.storage.interfaces import IArtifactArchive


@dataclass(frozen=True)
class FinishResult:
    changed: bool
    message: Message | None = None
    next_message: Message | None = None
    wake_message: Message | None = None
    cleanup: bool = False


def finish_message(result: FinishResult) -> Message | None:
    return result.message


def next_message(result: FinishResult) -> Message | None:
    return result.next_message


def wake_message(result: FinishResult) -> Message | None:
    return result.wake_message


class DownloadCompletion:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        delivery: IDeliveryCommands,
        archive: IArtifactArchive | None = None,
        outbox: IOutbox | None = None,
    ):
        self.jobs, self.quotas, self.delivery = jobs, quotas, delivery
        self.archive, self.outbox = archive, outbox

    @transactional
    async def _read(self, id: str):
        job = await self.jobs.get(id)
        if job is not None and job.parent_id is not None:
            parent = await self.jobs.get(job.parent_id)
            if (
                parent is not None
                and parent.owner_id == job.owner_id
                and parent.status == "planning"
                and parent.completed_items == job.parent_position
                and parent.total_items
            ):
                part = (
                    100
                    if job.status
                    in {"delivery_queued", "delivering", "completed"}
                    else (job.progress_percent or 0)
                )
                job = replace(
                    parent,
                    progress_percent=min(
                        99,
                        (parent.completed_items * 100 + part)
                        // parent.total_items,
                    ),
                    bytes=parent.bytes + job.bytes,
                )
        return job

    async def report(self, id: str) -> None:
        job = await self._read(id)
        if job is not None and job.status_message_id is not None:
            await self.delivery.progress(
                ProgressNotice(
                    owner_id=job.owner_id,
                    message_id=job.status_message_id,
                    job=job_view(job),
                )
            )

    @publish_message(wake_message)
    @publish_message(next_message)
    @publish_message(finish_message)
    @transactional
    @stage_message(wake_message)
    @stage_message(next_message)
    @stage_message(finish_message)
    async def complete(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
        consumed: int | None = None,
        archive_local: bool = True,
    ) -> FinishResult:
        changed = await self.jobs.finish(id, token, status, error, receipt)
        if changed and consumed is not None:
            await self.quotas.settle(id, consumed)
        job = await self.jobs.get(id) if changed else None
        message = (
            archive_message(id, token)
            if changed
            and status in {"completed", "partial"}
            and archive_local
            and job is not None
            and archive_candidate(job)
            and self.archive is not None
            and self.archive.enabled
            and self.outbox is not None
            else None
        )
        following = advance_message(job) if job is not None else None
        wake = coalesce_message(job.id) if job and job.pipeline else None
        cleanup = (
            changed
            and status in {"completed", "partial", "failed", "cancelled"}
            and message is None
        )
        return FinishResult(changed, message, following, wake, cleanup)

    async def finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
        consumed: int | None = None,
        archive_local: bool = True,
    ) -> bool:
        result = await self.complete(
            id, token, status, error, receipt, consumed, archive_local
        )
        return result.changed
