import asyncio

from papilio_tasks.apps.schedulers.backends.redis import RedisScheduler

from src.modules.downloads.interfaces import IDownloadWorker


class Download(RedisScheduler):
    def __init__(self, worker: IDownloadWorker):
        self.worker = worker

    async def run(self, id: str) -> None:
        try:
            await self.worker.process(id)
        except Exception as error:
            # Public-source exceptions may include secret URLs; log type only.
            raise RuntimeError(type(error).__name__) from None


class Recover(RedisScheduler):
    schedule = [{"interval": 10}]

    def __init__(self, worker: IDownloadWorker):
        self.worker = worker

    async def run(self) -> None:
        pending = await self.worker.pending()
        await asyncio.gather(*(Download.enqueue(id) for id in pending))


class CleanArtifacts(RedisScheduler):
    schedule = [{"interval": 300}]

    def __init__(self, worker: IDownloadWorker):
        self.worker = worker

    async def run(self) -> None:
        await self.worker.clean_artifacts()
