from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.schedulers.backends.rabbit import (
    RabbitQueue,
    RabbitScheduler,
)

from src.modules.delivery.domain.queued import (
    DELIVERY_GROUP,
    DELIVERY_KIND,
    REFERENCE_DELIVERY_KIND,
    delivery_event,
)
from src.modules.delivery.interfaces import IQueuedDelivery
from src.modules.downloads.app.coalescing import TransferCoalescing
from src.modules.downloads.app.dispatch import DownloadDelivery
from src.modules.downloads.app.spotify_collections import SpotifyCollections
from src.modules.downloads.domain.messages import (
    COALESCE_GROUP,
    COALESCE_KIND,
    DOWNLOAD_GROUP,
    DOWNLOAD_KIND,
    PERSONAL_GROUP,
    PREPARE_GROUP,
    PREPARE_KIND,
    REUSE_KIND,
)
from src.modules.downloads.interfaces import IDownloadWorker, JobData, Jobs
from src.modules.messaging.inbox.public import (
    IInbox,
    consume,
    current_attempt_token,
)
from src.modules.messaging.outbox.public import IOutbox


class Download(RabbitScheduler):
    queue = RabbitQueue(name="transfer")

    def __init__(
        self,
        worker: IDownloadWorker,
        jobs: Jobs,
        inbox: IInbox,
        outbox: IOutbox,
    ):
        self.worker, self.jobs, self.inbox, self.outbox = (
            worker,
            jobs,
            inbox,
            outbox,
        )

    @consume(DOWNLOAD_GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if (
            message is None
            or message.kind != DOWNLOAD_KIND
            or message.aggregate_id != id
        ):
            raise ValueError("invalid_download_message")
        try:
            await self.worker.process(id, current_attempt_token())
            if not await self._settled(id):
                raise RuntimeError("download_attempt_unfinished")
        except Exception as error:
            # Provider errors can include signed source URLs.
            raise RuntimeError(type(error).__name__) from None

    @transactional
    async def _settled(self, id: str) -> bool:
        job = await self.jobs.get(id)
        return job is not None and job.status not in {
            "queued",
            "downloading",
            "delivering",
        }


class Recover(RabbitScheduler):
    schedule = [{"interval": 10}]

    def __init__(self, worker: IDownloadWorker, outbox: IOutbox):
        self.worker, self.outbox = worker, outbox

    async def run(self) -> None:
        await self.worker.pending()
        await self.outbox.flush()


class CleanArtifacts(RabbitScheduler):
    schedule = [{"interval": 300}]

    def __init__(self, worker: IDownloadWorker):
        self.worker = worker

    async def run(self) -> None:
        await self.worker.clean_artifacts()


class SpotifyCollectionTask(RabbitScheduler):
    queue = RabbitQueue(name="transfer")

    def __init__(self, collections: "SpotifyCollections", inbox: IInbox):
        self.collections, self.inbox = collections, inbox

    @consume("downloads.spotify.v1")
    async def run(self, id: str) -> None:
        await self.collections.advance(id)


class PersonalCollectionTask(SpotifyCollectionTask):
    queue = RabbitQueue(name="fast")

    @consume(PERSONAL_GROUP)
    async def run(self, id: str) -> None:
        await self.collections.advance(id)


class PrepareDownload(RabbitScheduler):
    queue = RabbitQueue(name="transfer")
    fast_only = False

    def __init__(
        self,
        worker: IDownloadWorker,
        jobs: Jobs,
        inbox: IInbox,
        outbox: IOutbox,
        data: JobData,
        queued: IQueuedDelivery,
    ):
        self.worker, self.jobs, self.inbox, self.outbox = (
            worker,
            jobs,
            inbox,
            outbox,
        )
        self.data = data
        self.queued = queued

    @consume(PREPARE_GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if message is None or message.kind not in {PREPARE_KIND, REUSE_KIND}:
            raise ValueError("invalid_prepare_message")
        job = await self._job(message.aggregate_id)
        if job is None:
            return
        if not job.pipeline:
            raise ValueError("invalid_prepare_message")
        if (job.prepare_event_id or job.id) != message.id:
            return
        intent = await self.worker.process(
            job.id,
            current_attempt_token(),
            queued_delivery=True,
            fast_only=self.fast_only,
        )
        if intent is not None:
            persisted = await self.outbox.get(intent.id)
            if persisted != intent:
                raise RuntimeError("delivery_handoff_uncommitted")
            return
        latest = await self.jobs.get(job.id)
        if latest is not None and latest.status in {"queued", "downloading"}:
            raise RuntimeError("prepare_attempt_unfinished")
        if latest is not None and latest.status in {
            "delivery_queued",
            "delivering",
        }:
            committed = (
                await self.queued.committed(latest.id, latest.token)
                if latest.token
                else None
            )
            if (
                committed is None
                or await self.outbox.get(committed.id) != committed
            ):
                raise RuntimeError("delivery_handoff_uncommitted")

    @transactional
    async def _job(self, event: str):
        job = await self.data.by_prepare_event(event)
        return job


class PrepareCachedDownload(PrepareDownload):
    queue = RabbitQueue(name="fast")
    fast_only = True


class SendPreparedDownload(RabbitScheduler):
    queue = RabbitQueue(name="delivery")

    def __init__(
        self,
        dispatch: DownloadDelivery,
        queued: IQueuedDelivery,
        inbox: IInbox,
        outbox: IOutbox,
    ):
        self.dispatcher, self.queued, self.inbox, self.outbox = (
            dispatch,
            queued,
            inbox,
            outbox,
        )

    @consume(DELIVERY_GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if message is None or message.kind not in {
            DELIVERY_KIND,
            REFERENCE_DELIVERY_KIND,
        }:
            raise ValueError("invalid_delivery_message")
        token = current_attempt_token()
        if token is None:
            raise RuntimeError("missing_delivery_attempt")
        await self.dispatcher.dispatch(message, token)
        work = await self.queued.resolve(message.aggregate_id)
        if (
            work is not None
            and work.status in {"queued", "sending"}
            and delivery_event(work.id, work.cursor).id == message.id
        ):
            raise RuntimeError("delivery_step_unfinished")


class SendReferencedDownload(SendPreparedDownload):
    queue = RabbitQueue(name="fast")


class RecoverPreparedDelivery(RabbitScheduler):
    schedule = [{"interval": 10}]

    def __init__(self, queued: IQueuedDelivery):
        self.queued = queued

    async def run(self) -> None:
        await self.queued.recover()


class ReleaseTransferFollowers(RabbitScheduler):
    queue = RabbitQueue(name="fast")

    def __init__(
        self, coalescing: TransferCoalescing, inbox: IInbox, outbox: IOutbox
    ):
        self.coalescing, self.inbox, self.outbox = coalescing, inbox, outbox

    @consume(COALESCE_GROUP)
    async def run(self, id: str) -> None:
        message = await self.outbox.get(id)
        if message is None or message.kind != COALESCE_KIND:
            raise ValueError("invalid_transfer_followers_message")
        await self.coalescing.advance(message.aggregate_id)


class RecoverTransferFollowers(RabbitScheduler):
    schedule = [{"interval": 10}]

    def __init__(self, coalescing: TransferCoalescing):
        self.coalescing = coalescing

    async def run(self) -> None:
        await self.coalescing.recover()
