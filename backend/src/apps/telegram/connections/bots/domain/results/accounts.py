from dataclasses import dataclass, field
from datetime import datetime

from pydantic import SecretStr

from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
)


@dataclass(frozen=True, slots=True)
class TelegramBotIdentity:
    id: int
    name: str
    username: str | None
    inline_queries: bool = False


@dataclass(frozen=True, slots=True)
class TelegramBotIdentityCheck:
    identity: TelegramBotIdentity | None
    error_code: BotRegistrationError | None


@dataclass(frozen=True, slots=True)
class TelegramBotAccess:
    token: SecretStr = field(repr=False)
    owner_telegram_id: int | None


@dataclass(frozen=True, slots=True)
class TelegramBotObservation:
    id: int
    ciphertext: str = field(repr=False)
    name: str
    username: str | None
    owner_premium: bool | None
    connected: bool | None
    checked_at: datetime
    inline_queries: bool
