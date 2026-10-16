import asyncio
from collections.abc import Callable

from downloader_bot.interfaces import SharedArtifacts, TelegramDocuments
from downloader_contracts.api import DeliveryRequest, DeliveryResult


class DocumentDelivery:
    def __init__(
        self,
        files: SharedArtifacts,
        telegram: TelegramDocuments,
        caption: str = "فایل کامل",
        render_caption: Callable[[DeliveryRequest], str] | None = None,
    ):
        self.files, self.telegram = files, telegram
        self.caption = caption
        self.render_caption = render_caption
        self.slots = asyncio.Semaphore(1)

    async def send(self, request: DeliveryRequest) -> DeliveryResult:
        async with self.slots:
            try:
                path = await asyncio.to_thread(
                    self.files.verified_path, request
                )
            except OSError:
                return DeliveryResult(outcome="rejected")
            if path is None:
                return DeliveryResult(outcome="rejected")
            caption = (
                self.render_caption(request)
                if self.render_caption
                else self.caption
            )
            if request.media is not None:
                index = (
                    request.item_index
                    if request.item_index is not None
                    else -1
                )
                return await self.telegram.send_file(
                    request.owner_id,
                    path,
                    request.filename,
                    caption,
                    media=request.media,
                    details_action=f"md:{request.id}:{index}:0",
                )
            result = await self.telegram.send_file(
                request.owner_id, path, request.filename, caption
            )
            return result
