from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Protocol

from downloader_contracts.api import (
    DeliveryRequest,
    DeliveryResult,
    Notice,
    ProgressNotice,
)
from downloader_contracts.messaging import Message
from src.modules.delivery.domain.collections import (
    CollectionEvidence,
    CollectionReceipts,
    DeliveredOrigin,
    ItemChange,
    ItemPlan,
    ItemRecord,
)
from src.modules.delivery.domain.evidence import DeliveryEvidence
from src.modules.delivery.domain.models import (
    DeliveryWorkModel,
    TelegramFileModel,
)
from src.modules.delivery.domain.queued import WorkChange
from src.modules.delivery.domain.references import TelegramArtifact


class IDeliveryCommands(Protocol):
    async def progress(self, request: ProgressNotice) -> None: ...
    async def send(self, request: DeliveryRequest) -> DeliveryEvidence: ...
    async def notice(self, owner_id: int, error: str) -> None: ...


class TelegramGateway(Protocol):
    async def progress(self, request: ProgressNotice) -> None: ...
    async def send(self, request: DeliveryRequest) -> DeliveryResult: ...
    async def notice(self, request: Notice) -> None: ...


ReceiptObserver = Callable[
    [DeliveryRequest, DeliveryEvidence], Awaitable[bool]
]


class IOrderedDelivery(Protocol):
    async def prepare(self, requests: tuple[DeliveryRequest, ...]) -> None: ...
    async def claim(
        self, request: DeliveryRequest
    ) -> tuple[ItemRecord, bool]: ...
    async def send_collection(
        self,
        requests: tuple[DeliveryRequest, ...],
        observe: ReceiptObserver,
    ) -> CollectionEvidence: ...
    async def record(
        self, request: DeliveryRequest, evidence: DeliveryEvidence
    ) -> None: ...
    async def confirmed(self, job: str) -> CollectionReceipts: ...


class ItemData(Protocol):
    async def origins(self, owner: int) -> tuple[DeliveredOrigin, ...]: ...
    async def prepare(self, plans: tuple[ItemPlan, ...]) -> None: ...
    async def by_job(
        self, job: str, lock: bool = False
    ) -> tuple[ItemRecord, ...]: ...
    async def change(self, id: str, change: ItemChange) -> None: ...
    async def known_origins(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]: ...
    async def retryable_origins(
        self, owner: int, job: str
    ) -> tuple[str, ...]: ...


class IReceiptOrigins(Protocol):
    async def media(self, owner: int, job: str, index: int) -> dict | None: ...
    async def origins(self, owner: int) -> tuple[DeliveredOrigin, ...]: ...
    async def known_origins(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]: ...
    async def retryable_origins(
        self, owner: int, job: str
    ) -> tuple[str, ...]: ...


class ITelegramFileData(Protocol):
    async def available(
        self,
        owner: int,
        origin: str,
        profile: str,
        bot: int,
        since: datetime,
        max_bytes: int,
        public_only: bool = False,
    ) -> bool: ...
    async def find(
        self, owner: int, origin: str, profile: str, bot: int, since: datetime
    ) -> tuple[TelegramFileModel, ...]: ...
    async def remember(self, row: TelegramFileModel) -> None: ...
    async def invalidate(self, file_id: str, bot: int) -> None: ...


class ITelegramReferences(Protocol):
    async def available(
        self,
        owner: int,
        url: str,
        profile: str = "auto",
        public_only: bool = False,
    ) -> bool: ...
    async def find(
        self, owner: int, url: str, profile: str = "auto"
    ) -> tuple[TelegramArtifact, ...]: ...
    async def remember(
        self, request: DeliveryRequest, result: DeliveryResult
    ) -> None: ...


class IDeliveryWorkData(Protocol):
    async def stage_step(self, id: str, work: str, cursor: int) -> None: ...
    async def resolve(self, step: str) -> str | None: ...
    async def read(
        self, id: str, lock: bool = False
    ) -> DeliveryWorkModel | None: ...
    async def stage(self, row: DeliveryWorkModel) -> None: ...
    async def change(self, id: str, change: WorkChange) -> None: ...
    async def stale(self, now: datetime) -> tuple[DeliveryWorkModel, ...]: ...
    async def expire(self, ids: tuple[str, ...]) -> None: ...


class IQueuedDelivery(Protocol):
    async def committed(self, job: str, token: str) -> Message | None: ...
    async def resolve(
        self, step: str, lock: bool = False
    ) -> DeliveryWorkModel | None: ...
    async def stage(
        self,
        job: str,
        artifact_token: str,
        item_count: int,
        references: dict | None,
        public_cache: bool = False,
    ) -> Message: ...
    async def get(
        self, id: str, lock: bool = False
    ) -> DeliveryWorkModel | None: ...
    async def claim(self, id: str, token: str) -> DeliveryWorkModel | None: ...
    async def finish_item(
        self, id: str, token: str, outcome: str
    ) -> Message | None: ...
    async def recover(self) -> None: ...
