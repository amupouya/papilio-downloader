from downloader_contracts.api import DeliveryRequest, Notice, ProgressNotice
from src.modules.delivery.domain.evidence import DeliveryEvidence
from src.modules.delivery.interfaces import (
    ITelegramReferences,
    TelegramGateway,
)


class DeliveryCommands:
    def __init__(
        self,
        gateway: TelegramGateway,
        references: ITelegramReferences | None = None,
    ):
        self.references = references
        self.gateway = gateway

    async def progress(self, request: ProgressNotice) -> None:
        await self.gateway.progress(request)

    async def send(self, request: DeliveryRequest) -> DeliveryEvidence:
        result = await self.gateway.send(request)
        if self.references is not None:
            await self.references.remember(request, result)
        return DeliveryEvidence.from_response(
            result.outcome, result.message_id
        )

    async def notice(self, owner_id: int, error: str) -> None:
        request = Notice(owner_id=owner_id, error=error)
        await self.gateway.notice(request)
