from collections.abc import Sequence
from datetime import datetime

from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBotRecords,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotObservation,
)


class TelegramHealthRecords:
    def __init__(self, records: ITelegramBotRecords) -> None:
        self.records = records

    @transactional
    async def due(
        self, cutoff: datetime, limit: int
    ) -> Sequence[TelegramBotModel]:
        """Read the due accounts before performing any Telegram calls."""
        result = await self.records.due(cutoff, limit=limit)
        return result

    @transactional
    async def save(self, results: Sequence[TelegramBotObservation]) -> int:
        """Write the observed account updates in one native transaction."""
        count = await self.records.record_observations(results)
        return count
