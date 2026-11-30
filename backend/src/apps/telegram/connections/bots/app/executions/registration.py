from dishka import AsyncContainer
from papilio.infra.scopes import Inject, request_scoped

from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.app.services.verification import (
    BotRegistrationCompletion,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotIdentityCheck,
)


class BotRegistrationExecution:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    async def prepare(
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
    @request_scoped
    async def complete(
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
