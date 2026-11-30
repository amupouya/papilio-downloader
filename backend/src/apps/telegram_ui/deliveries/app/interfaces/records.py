from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.domain.models.records import UserProfileModel
from src.apps.telegram.appearance.content.domain.locales import TelegramLocale
from src.apps.telegram_ui.deliveries.domain.models.records import (
    TelegramDeliveryModel,
)
from src.apps.telegram_ui.deliveries.domain.requests import DeliveryRequestKey
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryCheck,
    DeliveryOutcome,
    DeliveryPreparation,
    DeliverySubmission,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class ITelegramRequests(Protocol):
    async def submit(
        self,
        bot_id: int,
        profile: UserProfileModel,
        key: DeliveryRequestKey,
        text: str,
        *,
        output_format: OutputFormat | None = None,
        locale: TelegramLocale = TelegramLocale.PERSIAN,
    ) -> DeliverySubmission: ...

    async def check(
        self, bot_id: int, profile_id: int, id: int
    ) -> DeliveryCheck | None: ...

    async def remember_message(
        self, bot_id: int, profile_id: int, id: int, message_id: int
    ) -> DeliveryStatus | None: ...

    async def owns_job(
        self, bot_id: int, profile_id: int, id: int, job_id: int
    ) -> bool: ...


class ITelegramDeliveryRecords(Protocol):
    async def reserve(self, row: TelegramDeliveryModel) -> int | None: ...

    async def attach(
        self, id: int, jobs: list[int], rejected: int
    ) -> None: ...

    async def remember_message(
        self, bot_id: int, profile_id: int, id: int, message_id: int
    ) -> DeliveryStatus | None: ...

    async def find_by_mini_app_key(
        self, bot_id: int, profile_id: int, request_id: int
    ) -> TelegramDeliveryModel | None: ...

    async def find_owned(
        self, bot_id: int, profile_id: int, id: int
    ) -> TelegramDeliveryModel | None: ...

    async def due(self, limit: int) -> Sequence[int]: ...

    async def take(self, id: int) -> TelegramDeliveryModel | None: ...

    async def postpone(self, id: int, due_at: datetime) -> None: ...

    async def finish(self, id: int, status: DeliveryStatus) -> bool: ...

    async def recover(self, cutoff: datetime, limit: int) -> None: ...


class ITelegramDeliveryExecution(Protocol):
    async def due(self, limit: int) -> Sequence[int]: ...

    async def prepare(self, id: int) -> DeliveryPreparation | None: ...

    async def finish(
        self, delivery: ReadyDelivery, outcome: DeliveryOutcome
    ) -> int | None: ...


class ITelegramDeliveryWorker(Protocol):
    async def run(self, limit: int) -> int: ...


class ITelegramFileDelivery(Protocol):
    async def send(self, delivery: ReadyDelivery) -> DeliveryOutcome: ...
