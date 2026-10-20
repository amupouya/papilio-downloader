from papilio_tasks.apps.schedulers.backends.rabbit import RabbitScheduler

from src.modules.billing.interfaces import StarRecovery


class ReconcileStars(RabbitScheduler):
    schedule = [{"interval": 60}]

    def __init__(self, recovery: StarRecovery):
        self.recovery = recovery

    async def run(self) -> None:
        try:
            await self.recovery.recover()
        except Exception as error:
            raise RuntimeError(type(error).__name__) from None
