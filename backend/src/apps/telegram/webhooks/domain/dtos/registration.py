from typing import Annotated

from aiogram.enums import UpdateType
from papilio.schemas.inputs import BaseDTO
from pydantic import (
    AfterValidator,
    Field,
    HttpUrl,
    Secret,
    StringConstraints,
    UrlConstraints,
)

from src.apps.telegram.webhooks.domain.dtos.validators.urls import WebhookURLs

type WebhookSecret = Secret[
    Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,256}$")]
]
type WebhookURL = Annotated[
    HttpUrl,
    UrlConstraints(allowed_schemes=["https"]),
    AfterValidator(WebhookURLs.check),
]


class TelegramWebhookRegistration(BaseDTO):
    url: WebhookURL
    secret_token: WebhookSecret = Field(repr=False)
    allowed_updates: Annotated[set[UpdateType], Field(min_length=1)]
