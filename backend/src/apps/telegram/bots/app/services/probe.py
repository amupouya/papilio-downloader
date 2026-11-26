from datetime import UTC, datetime

from src.apps.telegram.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
)
from src.apps.telegram.bots.app.services.credentials import TelegramCredentials
from src.apps.telegram.bots.domain.errors import TelegramAccountError
from src.apps.telegram.bots.domain.models.records import TelegramBotModel
from src.apps.telegram.bots.domain.results.accounts import (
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
