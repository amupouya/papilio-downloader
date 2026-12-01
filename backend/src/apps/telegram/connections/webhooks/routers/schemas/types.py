"""Validate the configured Telegram callback URL at HTTP entrypoints."""

from typing import Annotated

from pydantic import AfterValidator

from src.apps.telegram.connections.webhooks.app.validators.urls import (
    WebhookURLValidator,
)
from src.apps.telegram.connections.webhooks.domain.dtos.types import WebhookURL

WebhookUrlInput = Annotated[
    WebhookURL, AfterValidator(WebhookURLValidator.check)
]
