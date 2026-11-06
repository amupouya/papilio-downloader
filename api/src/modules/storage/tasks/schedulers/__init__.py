import asyncio

from papilio_tasks.apps.schedulers.backends.rabbit import (
    RabbitQueue,
    RabbitScheduler,
)

from src.modules.downloads.interfaces import JobData
from src.modules.messaging.inbox.public import (
    IInbox,
    consume,
    current_attempt_token,
)
from src.modules.messaging.outbox.public import IOutbox
from src.modules.recognition.interfaces import IRecognitionMaintenance
from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.domain.messages import (
    ARCHIVE_GROUP,
    ARCHIVE_KIND,
    archive_message,
)
from src.modules.storage.interfaces import (
    IArtifactArchive,
    IArtifactCleanup,
    IRecognitionInputs,
)


class SweepRecognitionInputs(RabbitScheduler):
    schedule = [{"interval": 300}]

    def __init__(
        self, inputs: IRecognitionInputs, recognition: IRecognitionMaintenance
    ):
        self.inputs, self.recognition = inputs, recognition

    async def run(self) -> None:
        protected = await self.recognition.active_inputs()
        await self.inputs.sweep(protected)


class ArchiveAttemptTask(RabbitScheduler):
    queue = RabbitQueue(name="archive")

    def __init__(
        self,
        inbox: IInbox,
        outbox: IOutbox,
        archive: IArtifactArchive,
        cleanup: IArtifactCleanup,
    ):
        self.inbox, self.outbox = inbox, outbox
        self.archive, self.cleanup = archive, cleanup

    @consume(ARCHIVE_GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if (
            message is None
            or message.group != ARCHIVE_GROUP
            or message.kind != ARCHIVE_KIND
            or message.aggregate_id != id
        ):
            raise ValueError("invalid_archive_message")
        token = current_attempt_token()
        if not self.archive.enabled or token is None:
            raise RuntimeError("archive_unavailable")
        heartbeat = asyncio.create_task(self._renew(id))
        try:
            receipt = await self.archive.persist(id)
            if receipt is not None:
                await self.cleanup.remove(receipt.id, receipt.token)
        finally:
            heartbeat.cancel()
            try:
                await heartbeat
            except asyncio.CancelledError:
                pass

    async def _renew(self, id: str) -> None:
        while True:
            await asyncio.sleep(30)
            token = current_attempt_token()
            if token is not None:
                await self.inbox.extend(id, ARCHIVE_GROUP, token, 900)


class ArchiveOldAttempts(RabbitScheduler):
    queue = RabbitQueue(name="archive")
    schedule = [{"interval": 60}]

    def __init__(
        self,
        jobs: JobData,
        cleanup: IArtifactCleanup,
        outbox: IOutbox,
        archive: IArtifactArchive,
    ):
        self.jobs, self.cleanup = jobs, cleanup
        self.outbox, self.archive = outbox, archive

    async def run(self) -> None:
        if not self.archive.enabled:
            return
        protected = await self.jobs.protected_artifacts()
        attempts = await self.cleanup.stale(
            protected, limit=5, age_seconds=300
        )
        for attempt in attempts:
            await self._queue(attempt)

    async def _queue(self, attempt: ArtifactAttempt) -> None:
        message = archive_message(attempt.id, attempt.token)
        await self.outbox.add((message,))
        await self.outbox.publish(message.id)
