from datetime import UTC, datetime

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
)
from src.apps.telegram.connections.bots.domain.errors import (
    TelegramAccountError,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
    TelegramBotObservation,
)


class TelegramBotProbe:
    def __init__(
        self,
        gateway: ITelegramAccountGateway,
        credentials: TelegramCredentials,
    ) -> None:
        self.gateway = gateway
        self.credentials = credentials

    async def observe(
        self, record: TelegramBotModel
    ) -> TelegramBotObservation:
        """Observe identity and Premium for the selected account."""
        connected = None
        premium = None
        name, username = record.name, record.username
        inline_queries = record.inline_queries
        try:
            access = TelegramBotAccess(
                self.credentials.open(record.ciphertext),
                record.owner_telegram_id,
            )
        except TelegramAccountError:
            pass
        else:
            check = await self.gateway.identify(access)
            identity = check.identity
            if check.error_code is BotRegistrationError.REJECTED:
                connected = False
            elif identity is not None and identity.id == record.telegram_id:
                connected = True
                name, username = identity.name, identity.username
                inline_queries = identity.inline_queries
                premium = await self.gateway.owner_premium(access)
        return TelegramBotObservation(
            record.id,
            record.ciphertext,
            name,
            username,
            premium,
            connected,
            datetime.now(UTC),
            inline_queries=inline_queries,
        )
