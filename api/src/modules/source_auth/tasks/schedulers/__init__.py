import asyncio

from papilio_tasks.apps.schedulers.backends.rabbit import RabbitScheduler

from src.modules.source_auth.interfaces import ISourceSessions


class CheckSession(RabbitScheduler):
    def __init__(self, sessions: ISourceSessions):
        self.sessions = sessions

    async def run(self, id: str) -> None:
        try:
            await self.sessions.check(id)
        except Exception as error:
            raise RuntimeError(type(error).__name__) from None


class ScheduleChecks(RabbitScheduler):
    schedule = [{"interval": 60}]

    def __init__(self, sessions: ISourceSessions):
        self.sessions = sessions

    async def run(self) -> None:
        pending = await self.sessions.due()
        await asyncio.gather(*(CheckSession.enqueue(id) for id in pending))
