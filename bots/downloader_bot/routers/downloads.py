import re
from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from downloader_bot.infra.backend import Backend, BackendFailed
from downloader_bot.presentation import STATUSES, error_text
from downloader_bot.resources import artwork
from downloader_contracts.api import Admission


class Updates:
    def __init__(self, backend: Backend, bot_id: int):
        self.backend, self.bot_id = backend, bot_id
        self.router = Router()
        self.router.message.filter(F.chat.type == "private")
        self.router.message.register(self.start, Command("start", "help"))
        self.router.message.register(self.jobs, Command("jobs"))
        self.router.message.register(self.usage, Command("usage"))
        self.router.callback_query.register(
            self.cancel, F.data.startswith("cancel:")
        )
        self.router.message.register(self.link, F.text)

    async def start(self, message: Message):
        await message.answer_photo(
            artwork("welcome"),
            caption=(
                "پاپیلیو 🦋\n\n"
                "لینک ویدئو، موسیقی یا فایل را بفرست؛ همین‌جا دریافتش کن.\n\n"
                "هر فایل تا ۲۰ مگابایت · ۵ گیگابایت رایگان در هر ۳۰ روز\n"
                "/jobs — دانلودهای من\n/usage — سهمیهٔ من"
            ),
        )

    async def link(self, message: Message):
        if not message.from_user or not message.text:
            return
        urls = re.findall(r"https?://[^\s<>]+", message.text)
        if len(urls) != 1:
            await message.answer("در هر پیام یک لینک بفرست.")
            return
        try:
            job = await self.backend.admit(
                Admission(
                    owner_id=message.from_user.id,
                    request_key=f"tg:{self.bot_id}:{message.message_id}",
                    url=urls[0],
                )
            )
            await message.answer_photo(
                artwork("download"),
                caption="لینکت رسید 🦋\nفایل را بعد از دانلود همین‌جا می‌فرستم.",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="لغو دانلود",
                                style="danger",
                                callback_data=f"cancel:{job.id}",
                            ),
                        ]
                    ]
                ),
            )
        except BackendFailed as error:
            await message.answer(error_text(str(error)))

    async def jobs(self, message: Message):
        if not message.from_user:
            return
        try:
            rows = await self.backend.jobs(message.from_user.id)
            text = (
                "\n".join(
                    f"{STATUSES.get(row.status, row.status)} · "
                    f"{row.bytes / 1_000_000:.2f} MB"
                    for row in rows
                )
                or "هنوز دانلودی نداری. برای شروع یک لینک بفرست."
            )
            image = (
                "complete"
                if rows and all(row.status == "completed" for row in rows)
                else "download"
                if rows
                else "welcome"
            )
            await message.answer_photo(
                artwork(image), caption="دانلودهای من\n\n" + text
            )
        except BackendFailed as error:
            await message.answer(error_text(str(error)))

    async def usage(self, message: Message):
        if not message.from_user:
            return
        try:
            quota = await self.backend.usage(message.from_user.id)
            await message.answer(
                "سهمیهٔ من\n\n"
                f"دانلودشده: {quota['consumed'] / 1_000_000_000:.3f} از ۵ GB\n"
                f"در حال دانلود: {quota['reserved'] / 1_000_000:.1f} مگابایت"
            )
        except BackendFailed as error:
            await message.answer(error_text(str(error)))

    async def cancel(self, callback: CallbackQuery):
        await callback.answer()
        try:
            id = str(UUID((callback.data or "").split(":", 1)[1]))
            await self.backend.cancel(callback.from_user.id, id)
            text = "درخواست لغو ثبت شد. دانلود متوقف می‌شود."
        except (ValueError, IndexError, BackendFailed) as error:
            text = error_text(str(error))
        if isinstance(callback.message, Message):
            await callback.message.answer(text)
