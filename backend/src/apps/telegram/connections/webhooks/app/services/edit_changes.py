from papilio.infra.db.tools.conflicts import handle_conflicts
from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
    ITelegramCredentials,
)
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangeRepository,
)
from src.apps.telegram.connections.webhooks.domain.models.db import (
    TelegramWebhookChangeModel,
)
from src.apps.telegram.connections.webhooks.domain.models.events import (
    WebhookChangeRequested,
)
from src.apps.telegram.connections.webhooks.domain.models.progress import (
    WebhookTarget,
)
from src.apps.telegram.connections.webhooks.infra.broker.publishers import (
    webhook_change_requested,
)
from src.shared.messenger.changes import TelegramChangeStatus


class WebhookChangeService:
    def __init__(
        self,
        bots: ITelegramBots,
        records: IWebhookChangeRepository,
        credentials: ITelegramCredentials,
        outbox: OutboxWriter,
    ) -> None:
        self.bots = bots
        self.records = records
        self.credentials = credentials
        self.outbox = outbox

    @staticmethod
    def _event(record: TelegramWebhookChangeModel) -> WebhookChangeRequested:
        return WebhookChangeRequested.model_construct(id=record.id)

    @transactional
    @handle_conflicts(
        entity="TelegramWebhookChange",
        message="A webhook change is already pending",
        message_code="telegram_webhook_change_pending",
    )
    @outbox.publish(
        webhook_change_requested,
        select=_event,
    )
    async def submit(
        self, bot_id: int, target: WebhookTarget | None
    ) -> TelegramWebhookChangeModel:
        """Store one webhook change and its durable event.

        Args:
            bot_id: Confirmed local bot ID.
            target: Desired callback and allowed updates, or None to remove it.
        Returns:
            The committed queued change and its tracking ID.
        Raises:
            NotFoundException: The bot does not exist.
            ConflictException: Another change for this bot is active.
        """
        await self.bots.get(bot_id)
        secret = None
        if target is not None and target.secret is not None:
            secret = self.credentials.seal(target.secret)
        result = await self.records.create(
            TelegramWebhookChangeModel.model_construct(
                bot_id=bot_id,
                status=TelegramChangeStatus.QUEUED,
                url=None if target is None else target.url,
                allowed_updates=[]
                if target is None
                else list(target.allowed_updates),
                secret_ciphertext=secret,
            )
        )
        return result
