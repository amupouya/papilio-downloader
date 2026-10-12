from typing import Protocol

from downloader_contracts.api import (
    DeliveryRequest,
    DeliveryResult,
    Notice,
    ProgressNotice,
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
