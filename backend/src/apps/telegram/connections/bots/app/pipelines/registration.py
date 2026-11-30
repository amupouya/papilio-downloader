from dishka import AsyncContainer
from papilio.infra.scopes import Inject, request_scoped

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.app.services.verification import (
    BotRegistrationCompletion,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
    TelegramBotIdentityCheck,
)
from src.apps.telegram.connections.bots.domain.models.db import (
    BotRegistrationModel,
)


class BotRegistrationPipeline:
    def __init__(
        self,
        container: AsyncContainer,
        gateway: ITelegramAccountGateway,
        credentials: TelegramCredentials,
    ) -> None:
        self.container = container
        self.gateway = gateway
        self.credentials = credentials

    async def verify(self, id: int) -> None:
        """Verify a candidate with Telegram outside the database scopes.

        Args:
            id: Registration identity.
        Returns:
            None after writing a terminal result or skipping completed work.
        """
        attempt = await self._prepare(id)
        if attempt is not None and attempt.ciphertext is not None:
            access = TelegramBotAccess(
                self.credentials.open(attempt.ciphertext),
                attempt.owner_telegram_id,
            )
            check = await self.gateway.identify(access)
            premium = None
            if check.identity is not None:
                premium = await self.gateway.owner_premium(access)
            await self._complete(id, check, premium)

    @request_scoped
    async def _prepare(
        self,
        id: int,
        *,
        attempts: IBotRegistrationRecords = Inject(),
    ) -> BotRegistrationModel | None:
        """Read one queue candidate and release its database scope.

        Args:
            id: Registration identity from the event.
            attempts: Scoped registration record owner.
        Returns:
            The queued candidate, or None for a missing or completed attempt.
        """
        result = await attempts.find_pending(id, BotRegistrationStatus.QUEUED)
        return result

    @request_scoped
    async def _complete(
        self,
        id: int,
        check: TelegramBotIdentityCheck,
        premium: bool | None,
        *,
        completion: BotRegistrationCompletion = Inject(),
    ) -> None:
        """Run completion in its own request scope.

        Args:
            id: Registration identity from the event.
            check: Verified Telegram identity or safe verification error.
            premium: Premium status, if observed for the configured owner.
            completion: Request-scoped transaction owner.
        Returns:
            None.
        """
        await completion.complete(id, check, premium)
