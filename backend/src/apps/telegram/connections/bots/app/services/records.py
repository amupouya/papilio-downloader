from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import PagedType
from papilio.tools.checks import Checks

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBotRecords,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.domain.dtos.records import (
    TelegramBotPage,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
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
        """Materialize a required bot credential.

        Args:
            id: Local bot ID.
        Returns:
            The decrypted bot access for this operation.
        Raises:
            NotFoundException: The bot does not exist.
            TelegramAccountError: The stored credential could not be opened.
        """
        record = await self.get(id)
        return self._materialize_access(record)

    @transactional
    async def find_access(self, id: int) -> TelegramBotAccess | None:
        """Materialize a bot credential when the local record exists.

        Args:
            id: Local bot ID.
        Returns:
            The decrypted bot access or None when no record matches.
        Raises:
            TelegramAccountError: The stored credential could not be opened.
        """
        record = await self.records.get_by_id(id)
        return None if record is None else self._materialize_access(record)

    def _materialize_access(
        self, record: TelegramBotModel
    ) -> TelegramBotAccess:
        return TelegramBotAccess(
            self.credentials.open(record.ciphertext), record.owner_telegram_id
        )
