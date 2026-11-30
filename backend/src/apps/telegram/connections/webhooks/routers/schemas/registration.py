"""HTTP input for Telegram's native webhook registration."""

from typing import Annotated

from aiogram.enums import UpdateType
from papilio.schemas.inputs import BaseDTO
from pydantic import Field

from src.apps.telegram.connections.webhooks.domain.dtos.registration import (
    WebhookSecret,
    WebhookURL,
)


class TelegramWebhookRegistration(BaseDTO):
    url: WebhookURL
    secret_token: WebhookSecret = Field(repr=False)
    allowed_updates: Annotated[set[UpdateType], Field(min_length=1)]
