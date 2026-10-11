from papilio_tasks.apps.schedulers.backends.redis import RedisScheduler

from src.modules.downloads.app.worker import Worker


class Download(RedisScheduler):
    def __init__(self, worker: Worker):
        self.worker = worker

    async def run(self, id: str) -> None:
        try:
            await self.worker.process(id)
        except Exception as error:
            # Public-source exceptions may include secret URLs; log type only.
            raise RuntimeError(type(error).__name__) from None


class Recover(RedisScheduler):
    schedule = [{"interval": 10}]

    def __init__(self, worker: Worker):
        self.worker = worker

    async def run(self) -> None:
        for id in await self.worker.pending():
            await Download.enqueue(id)
