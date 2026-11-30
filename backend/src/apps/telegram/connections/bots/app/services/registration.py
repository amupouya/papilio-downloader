from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.domain.dtos.bots import (
    TelegramBotWrite,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.db import (
    BotRegistrationModel,
)
from src.apps.telegram.connections.bots.domain.models.events import (
    BotRegistrationRequested,
)
from src.apps.telegram.connections.bots.infra.broker.publishers import (
    registration_requested,
)


class BotRegistrationService:
    def __init__(
        self,
        records: IBotRegistrationRecords,
        credentials: TelegramCredentials,
        outbox: OutboxWriter,
    ) -> None:
        self.records = records
        self.credentials = credentials
        self.outbox = outbox

    @staticmethod
    def _event(record: BotRegistrationModel) -> BotRegistrationRequested:
        return BotRegistrationRequested.model_construct(id=record.id)

    @transactional
    @outbox.publish(
        registration_requested,
        select=_event,
    )
    async def register(self, data: TelegramBotWrite) -> BotRegistrationModel:
        """Store the candidate and register its durable verification event.

        Args:
            data: Validated BotFather token and optional Telegram owner ID.
        Returns:
            The queued registration with its local tracking identity.
        Raises:
            TelegramAccountError: The token cannot be encrypted.
        """
        record = await self.records.create(
            BotRegistrationModel.model_construct(
                status=BotRegistrationStatus.QUEUED,
                ciphertext=self.credentials.seal(data.token),
                owner_telegram_id=data.owner_telegram_id,
            )
        )
        return record
