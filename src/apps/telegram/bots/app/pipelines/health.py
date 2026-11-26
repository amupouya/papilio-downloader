from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from anyio import CapacityLimiter, create_task_group
from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
    ITelegramBotRecords,
)
from src.apps.telegram.bots.app.services.credentials import TelegramCredentials
from src.apps.telegram.bots.domain.errors import TelegramAccountError
from src.apps.telegram.bots.domain.models.records import TelegramBotModel
from src.apps.telegram.bots.domain.results.accounts import (
    TelegramBotAccess,
    TelegramBotObservation,
)


class TelegramBotHealth:
    check_after = timedelta(minutes=1)
    concurrency = 8

    def __init__(
        self,
        records: ITelegramBotRecords,
        gateway: ITelegramAccountGateway,
        credentials: TelegramCredentials,
    ) -> None:
        self.records = records
        self.gateway = gateway
        self.credentials = credentials

    async def refresh(self, limit: int) -> int:
        """Refresh one bounded batch of due bots concurrently."""
        due = await self._due(limit)
        if not due:
            return 0
        results: list[TelegramBotObservation] = []
        capacity = CapacityLimiter(self.concurrency)

        async def check(bot: TelegramBotModel) -> None:
            async with capacity:
                result = await self._observe(bot)
            results.append(result)

        async with create_task_group() as group:
            for bot in due:
                group.start_soon(check, bot)
        count = await self._record(results)
        return count

    async def _observe(
        self, record: TelegramBotModel
    ) -> TelegramBotObservation:
        connected = None
        premium = None
        name, username = record.name, record.username
        try:
            access = TelegramBotAccess(
                self.credentials.open(record.ciphertext),
                record.owner_telegram_id,
            )
            verified = await self.gateway.identify(access)
        except TelegramAccountError as error:
            if error.message_code == "telegram_bot_rejected":
                connected = False
        else:
            if verified.id == record.telegram_id:
                connected = True
                name, username = verified.name, verified.username
                premium = await self.gateway.owner_premium(access)
        return TelegramBotObservation(
            record.id,
            record.ciphertext,
            name,
            username,
            premium,
            connected,
            datetime.now(UTC),
        )

    @transactional
    async def _due(self, limit: int) -> Sequence[TelegramBotModel]:
        cutoff = datetime.now(UTC) - self.check_after
        result = await self.records.due(cutoff, limit=limit)
        return result

    @transactional
    async def _record(self, results: Sequence[TelegramBotObservation]) -> int:
        count = await self.records.record_observations(results)
        return count
