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
        self.references = asyncio.Semaphore(4)

    async def send(self, request: DeliveryRequest) -> DeliveryResult:
        if request.telegram_file_id is not None:
            async with self.references:
                result = await self._send(request, None)
                return result
        async with self.slots:
            try:
                path = await asyncio.to_thread(
                    self.files.verified_path, request
                )
            except OSError:
                return DeliveryResult(outcome="rejected")
            if path is None:
                return DeliveryResult(outcome="rejected")
            result = await self._send(request, path)
            if result.outcome == "sent":
                try:
                    digest = await asyncio.to_thread(
                        path.with_suffix(".sha256").read_text
                    )
                    result = result.model_copy(
                        update={"sha256": digest.strip()}
                    )
                except OSError:
                    pass
            return result

    async def _send(self, request: DeliveryRequest, path) -> DeliveryResult:
        caption = (
            self.render_caption(request)
            if self.render_caption
            else self.caption
        )
        index = request.item_index if request.item_index is not None else -1
        action = f"md:{request.id}:{index}:0" if request.media else None
        if request.telegram_file_id is not None:
            result = await self.telegram.send_file(
                request.owner_id,
                None,
                request.filename,
                caption,
                file_id=request.telegram_file_id,
                media=request.media,
                details_action=action,
            )
        elif request.media is not None:
            result = await self.telegram.send_file(
                request.owner_id,
                path,
                request.filename,
                caption,
                media=request.media,
                details_action=action,
            )
        else:
            result = await self.telegram.send_file(
                request.owner_id,
                path,
                request.filename,
                caption,
            )
        return result
