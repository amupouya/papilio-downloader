"""Owner-checked, paginated public metadata without another media send."""

from typing import Protocol
from uuid import UUID

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.telegram import keyboard
from downloader_bot.presentation_media import details_screen
from downloader_contracts.media import MediaMetadata


class MediaDetails(Protocol):
    async def media_details(
        self, owner: int, job: str, index: int
    ) -> MediaMetadata: ...


class MediaUpdates:
    def __init__(self, backend: MediaDetails):
        self.backend = backend
        self.router = Router(name="media-details")
        self.router.callback_query.register(
            self.details, F.data.startswith("md:")
        )

    async def details(self, query: CallbackQuery) -> None:
        if not isinstance(query.message, Message) or not query.data:
            return
        try:
            _, job, index, page = query.data.split(":")
            job = str(UUID(job))
            member, position = int(index), int(page)
            if member < -1 or member > 49 or position < 0 or position > 200:
                raise ValueError("invalid_page")
        except ValueError:
            await query.answer("این صفحه معتبر نیست.")
            return
        # In a channel, open the details privately; never disclose an owner's
        # metadata page to an unrelated chat or trust a callback's owner ID.
        if query.message.chat.id != query.from_user.id:
            await query.answer(
                "اطلاعات کامل را در گفت‌وگوی خصوصی بات باز کن.", show_alert=True
            )
            return
        try:
            media = await self.backend.media_details(
                query.from_user.id, job, member
            )
        except DownloadRequestFailed:
            await query.answer(
                "اطلاعات این فایل در دسترس نیست.", show_alert=True
            )
            return
        await query.answer()
        screen = details_screen(media, job, member, position)
        if (
            query.message.video
            or query.message.audio
            or query.message.document
            or query.message.photo
        ):
            await query.message.answer(
                screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
            )
        else:
            await query.message.edit_text(
                screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
            )
