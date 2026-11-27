from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import PagedType
from papilio.tools.checks import Checks

from src.apps.telegram.bots.app.interfaces.accounts import (
    ITelegramBotRecords,
)
from src.apps.telegram.bots.app.services.credentials import TelegramCredentials
from src.apps.telegram.bots.domain.dtos.records import (
    TelegramBotPage,
)
from src.apps.telegram.bots.domain.models.records import TelegramBotModel
from src.apps.telegram.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class TelegramBots(Checks[TelegramBotModel]):
    entity = "TelegramBot"

    def __init__(
        self,
        records: ITelegramBotRecords,
        credentials: TelegramCredentials,
    ) -> None:
        self.records = records
        self.credentials = credentials

    @transactional
    async def get(self, id: int) -> TelegramBotModel:
        """Require a registered local bot by its numeric ID."""
        record = await self.records.get_by_id(id)
        return self._check_for_existence("id", id, record)

    async def list(
        self, query: TelegramBotPage
    ) -> PagedType[TelegramBotModel]:
        """Read the requested page of local bots."""
        result = await self.records.page(
            limit=query.per_page, offset=(query.page - 1) * query.per_page
        )
        return result

    @transactional
    async def access(self, id: int) -> TelegramBotAccess:
        """Materialize the credential for an authorized operation."""
        record = await self.get(id)
        return TelegramBotAccess(
            self.credentials.open(record.ciphertext), record.owner_telegram_id
        )
