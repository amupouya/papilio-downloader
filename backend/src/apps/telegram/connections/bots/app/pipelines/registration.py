from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationExecution,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class BotRegistrationPipeline:
    def __init__(
        self,
        execution: IBotRegistrationExecution,
        gateway: ITelegramAccountGateway,
        credentials: TelegramCredentials,
    ) -> None:
        self.execution = execution
        self.gateway = gateway
        self.credentials = credentials

    async def verify(self, id: int) -> None:
        """Verify a candidate with Telegram outside the database scopes.

        Args:
            id: Registration identity.
        Returns:
            None after writing a terminal result or skipping completed work.
        """
        attempt = await self.execution.prepare(id)
        if attempt is not None and attempt.ciphertext is not None:
            access = TelegramBotAccess(
                self.credentials.open(attempt.ciphertext),
                attempt.owner_telegram_id,
            )
            check = await self.gateway.identify(access)
            premium = None
            if check.identity is not None:
                premium = await self.gateway.owner_premium(access)
            await self.execution.complete(id, check, premium)
