from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.audience.memberships.domain.models.access import (
    PromotionMembership,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.notices import (
    DeliveryNotices,
    FileExpiry,
    SavedFileAction,
)
from src.apps.telegram_ui.deliveries.domain.models.progress import (
    PendingDelivery,
)
from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class DeliveryAccepted:
    id: int
    accepted: int
    rejected: int
    new_jobs: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class DeliverySubmission:
    admission: DeliveryAccepted | None = None
    membership: PromotionMembership | None = None


@dataclass(frozen=True, slots=True)
class DeliveryCheck:
    status: DeliveryStatus
    ready: int
    total: int
    job_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class DeliveryFile:
    download_id: int
    file_id: int
    channel: DownloadChannel
    expiry: FileExpiry | None = None


@dataclass(frozen=True, slots=True)
class ReadyDelivery:
    id: int
    profile_id: int
    chat_id: int
    access: TelegramBotAccess
    files: tuple[DeliveryFile, ...]
    incomplete: bool
    unconfirmed: bool = False
    notices: DeliveryNotices = field(default_factory=DeliveryNotices)
    bot_id: int | None = None
    saved_file: SavedFileAction | None = None
    message_id: int | None = None
    texts: Mapping[str, str] = field(default_factory=dict)
    status_button: TelegramButtonAppearance | None = None
    thread_id: int | None = None
    reply_to_message_id: int | None = None
    credit_user: bool = True
    kind: Literal["ready"] = "ready"


type DeliveryPreparation = PendingDelivery | ReadyDelivery


@dataclass(frozen=True, slots=True)
class ConfirmedFile:
    file: DeliveryFile
    size_bytes: int
    confirmed_at: datetime


@dataclass(frozen=True, slots=True)
class DeliveryOutcome:
    status: DeliveryStatus
    confirmed: tuple[ConfirmedFile, ...] = ()
