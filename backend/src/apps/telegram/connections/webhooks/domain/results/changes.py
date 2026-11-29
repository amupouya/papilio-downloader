from dataclasses import dataclass, field

from pydantic import Secret, SecretStr

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


@dataclass(frozen=True, slots=True)
class WebhookTarget:
    url: str
    allowed_updates: tuple[str, ...]
    secret: Secret[str] | SecretStr | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class WebhookChangeJob:
    access: TelegramBotAccess
    target: WebhookTarget | None


@dataclass(frozen=True, slots=True)
class WebhookClaim:
    job: WebhookChangeJob | None = None
    retry_later: bool = False
