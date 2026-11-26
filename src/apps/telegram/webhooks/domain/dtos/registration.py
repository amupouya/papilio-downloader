from typing import Annotated

from aiogram.enums import UpdateType
from papilio.schemas.inputs import BaseDTO
from pydantic import (
    Field,
    HttpUrl,
    Secret,
    StringConstraints,
    UrlConstraints,
    field_validator,
)

type WebhookSecret = Secret[
    Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,256}$")]
]


class TelegramWebhookRegistration(BaseDTO):
    url: Annotated[HttpUrl, UrlConstraints(allowed_schemes=["https"])]
    secret_token: WebhookSecret = Field(repr=False)
    allowed_updates: Annotated[set[UpdateType], Field(min_length=1)]

    @field_validator("url")
    @classmethod
    def validate_callback(cls, url: HttpUrl) -> HttpUrl:
        """Accept a Telegram-supported HTTPS endpoint with a plain path."""
        if (
            url.port not in (443, 80, 88, 8443)
            or url.username is not None
            or url.password is not None
            or url.query is not None
            or url.fragment is not None
        ):
            raise ValueError("Invalid Telegram webhook endpoint")
        return url
