from datetime import UTC, datetime, timedelta

from anyio import CapacityLimiter, create_task_group

from src.apps.telegram.connections.bots.app.services.health import (
    TelegramHealthRecords,
)
from src.apps.telegram.connections.bots.app.services.probe import (
    TelegramBotProbe,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotObservation,
)


class TelegramBotHealth:
    check_after = timedelta(minutes=1)
    concurrency = 8

    def __init__(
        self,
        records: TelegramHealthRecords,
        probe: TelegramBotProbe,
    ) -> None:
        self.records = records
        self.probe = probe

    async def refresh(self, limit: int) -> int:
        """Refresh one bounded batch of due bots concurrently."""
        cutoff = datetime.now(UTC) - self.check_after
        due = await self.records.due(cutoff, limit)
        results: list[TelegramBotObservation] = []
        if due:
            capacity = CapacityLimiter(self.concurrency)

            async def check(bot: TelegramBotModel) -> None:
                async with capacity:
                    result = await self.probe.observe(bot)
                results.append(result)

            async with create_task_group() as group:
                for bot in due:
                    group.start_soon(check, bot)
        count = await self.records.save(results) if results else 0
        return count
