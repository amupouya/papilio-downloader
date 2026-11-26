from datetime import UTC, datetime

from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import PagedType
from papilio.tools.checks import Checks
from pydantic import SecretStr

from src.apps.telegram.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
    ITelegramBotRecords,
)
from src.apps.telegram.bots.app.services.credentials import TelegramCredentials
from src.apps.telegram.bots.domain.dtos.records import (
    TelegramBotPage,
    TelegramBotWrite,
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
        gateway: ITelegramAccountGateway,
        credentials: TelegramCredentials,
    ) -> None:
        self.records = records
        self.gateway = gateway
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

    async def register(self, data: TelegramBotWrite) -> TelegramBotModel:
        """Verify a credential, then atomically save its encrypted record."""
        access = TelegramBotAccess(
            SecretStr(data.token.get_secret_value()), data.owner_telegram_id
        )
        identity = await self.gateway.identify(access)
        premium = await self.gateway.owner_premium(access)
        record = TelegramBotModel(
            telegram_id=identity.id,
            name=identity.name,
            username=identity.username,
            owner_telegram_id=data.owner_telegram_id,
            owner_premium=premium,
            connected=True,
            checked_at=datetime.now(UTC),
            ciphertext=self.credentials.seal(access.token),
        )
        result = await self._save(record)
        return result

    @transactional
    async def access(self, id: int) -> TelegramBotAccess:
        """Materialize the credential for an authorized operation."""
        record = await self.get(id)
        return TelegramBotAccess(
            self.credentials.open(record.ciphertext), record.owner_telegram_id
        )

    @transactional
    async def _save(self, record: TelegramBotModel) -> TelegramBotModel:
        result = await self.records.save(record)
        return result
