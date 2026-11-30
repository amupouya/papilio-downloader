from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBotRecords,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotIdentityCheck,
)


class BotRegistrationCompletion:
    def __init__(
        self, attempts: IBotRegistrationRecords, bots: ITelegramBotRecords
    ) -> None:
        self.attempts = attempts
        self.bots = bots

    @transactional
    async def complete(
        self,
        id: int,
        check: TelegramBotIdentityCheck,
        premium: bool | None,
    ) -> None:
        """Commit the terminal attempt and any confirmed bot together.

        Args:
            id: Identity of the attempt that was checked.
            check: Telegram's verified identity or a safe failure code.
            premium: Observed owner membership, if known.
        Returns:
            None. Replays of completed attempts leave the records unchanged.
        """
        attempt = await self.attempts.lock_pending(
            id, BotRegistrationStatus.QUEUED
        )
        if attempt is not None:
            identity = check.identity
            if identity is not None and attempt.ciphertext is not None:
                bot = await self.bots.save(
                    TelegramBotModel.model_construct(
                        telegram_id=identity.id,
                        name=identity.name,
                        username=identity.username,
                        inline_queries=identity.inline_queries,
                        owner_telegram_id=attempt.owner_telegram_id,
                        owner_premium=premium,
                        connected=True,
                        checked_at=utc_now(),
                        ciphertext=attempt.ciphertext,
                    )
                )
                await self.attempts.finish(
                    id,
                    status=BotRegistrationStatus.CONFIRMED,
                    bot_id=bot.id,
                    error_code=None,
                )
            else:
                await self.attempts.finish(
                    id,
                    status=BotRegistrationStatus.FAILED,
                    bot_id=None,
                    error_code=check.error_code
                    or BotRegistrationError.UNCONFIRMED,
                )
