from collections.abc import Awaitable, Callable
from typing import Protocol

from downloader_contracts.api import (
    DeliveryRequest,
    DeliveryResult,
    Notice,
    ProgressNotice,
)
from src.modules.delivery.domain.collections import (
    CollectionEvidence,
    CollectionReceipts,
    DeliveredOrigin,
    ItemChange,
    ItemPlan,
    ItemRecord,
)
from src.modules.delivery.domain.evidence import DeliveryEvidence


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
