from dataclasses import dataclass

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.memberships.domain.results.access import (
    PromotionMembership,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


@dataclass(frozen=True, slots=True)
class DeliveryAccepted:
    id: int
    accepted: int
    rejected: int


@dataclass(frozen=True, slots=True)
class DeliverySubmission:
    admission: DeliveryAccepted | None = None
    membership: PromotionMembership | None = None


@dataclass(frozen=True, slots=True)
class DeliveryCheck:
    status: DeliveryStatus
    ready: int
    total: int


@dataclass(frozen=True, slots=True)
class ReadyDelivery:
    id: int
    chat_id: int
    access: TelegramBotAccess
    files: tuple[int, ...]
    incomplete: bool
    unconfirmed: bool = False
