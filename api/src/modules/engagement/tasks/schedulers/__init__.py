from papilio_tasks.apps.schedulers.backends.rabbit import (
    RabbitQueue,
    RabbitScheduler,
)

from src.modules.engagement.app.commands import EngagementCommands
from src.modules.engagement.app.runner import ReminderRunner


class PlanReminders(RabbitScheduler):
    schedule = [{"interval": 60}]

    def __init__(self, command: EngagementCommands):
        self.command = command

    async def run(self) -> None:
        await self.command.plan()


class SendReminders(RabbitScheduler):
    queue = RabbitQueue(name="notifications")
    schedule = [{"interval": 5}]

    def __init__(self, runner: ReminderRunner):
        self.runner = runner

    async def run(self) -> None:
        await self.runner.run()
