from typing import Self

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType

from src.apps.telegram.connections.webhooks.domain.models.changes import (
    TelegramWebhookChangeModel,
)


class WebhookChangeRequested(BaseDTO):
    id: IdType

    @classmethod
    def from_record(cls, record: TelegramWebhookChangeModel) -> Self:
        """Select the persisted change identity as the only event field."""
        return cls.model_construct(id=record.id)
