from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.schedulers.backends.rabbit import RabbitScheduler

from src.modules.downloads.app.spotify_collections import SpotifyCollections
from src.modules.downloads.domain.messages import DOWNLOAD_GROUP, DOWNLOAD_KIND
from src.modules.downloads.interfaces import IDownloadWorker, Jobs
from src.modules.messaging.inbox.public import (
    IInbox,
    consume,
    current_attempt_token,
)
from src.modules.messaging.outbox.public import IOutbox


class Download(RabbitScheduler):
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
    def __init__(self, collections: "SpotifyCollections", inbox: IInbox):
        self.collections, self.inbox = collections, inbox

    @consume("downloads.spotify.v1")
    async def run(self, id: str) -> None:
        await self.collections.advance(id)
