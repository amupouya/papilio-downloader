from uuid import UUID

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, ForceReply, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.screens import Screen
from downloader_bot.infra.telegram import keyboard
from downloader_bot.interfaces import IDownloadRequests, IProgressMessages
from downloader_bot.presentation import (
    error_text,
    help_screen,
    history_screen,
    home_screen,
    job_screen,
    usage_screen,
)
from downloader_bot.resources import artwork
from downloader_contracts.api import ProgressNotice


async def edit_screen(message: Message, screen: Screen) -> None:
    try:
        await message.edit_text(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )
    except TelegramBadRequest as error:
        if "message is not modified" not in str(error).lower():
            raise


class Updates:
    def __init__(
        self, requests: IDownloadRequests, progress: IProgressMessages
    ):
        self.requests = requests
        self.progress = progress
        self.router = Router()
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.start, Command("start"))
        self.router.message.register(self.help, Command("help"))
        self.router.message.register(self.jobs, Command("jobs"))
        self.router.message.register(self.usage, Command("usage"))
        self.router.callback_query.register(
            self.menu, F.data.startswith("menu:")
        )
        self.router.callback_query.register(
            self.history, F.data.startswith("history:")
        )
        self.router.callback_query.register(
            self.detail, F.data.startswith("job:")
        )
        self.router.callback_query.register(
            self.cancel, F.data.startswith("cancel:")
        )
        self.router.message.register(self.link, F.text)

    async def start(self, message: Message):
        screen = home_screen()
        await message.answer_photo(
            artwork("welcome"),
            caption=screen.text,
            parse_mode="HTML",
            reply_markup=keyboard(screen),
        )

    async def help(self, message: Message):
        screen = help_screen()
        await message.answer_photo(
            artwork("download"),
            caption=screen.text,
            parse_mode="HTML",
            reply_markup=keyboard(screen),
        )

    async def link(self, message: Message):
        if not message.from_user or not message.text:
            return
        pending = await message.reply(
            "<b>بررسی لینک</b>\nدر حال آماده‌کردن دریافت…", parse_mode="HTML"
        )
        try:
            job = await self.requests.submit(
                message.from_user.id,
                message.message_id,
                message.text,
                pending.message_id,
            )
            if job.status_message_id is not None:
                await self.progress.update(
                    ProgressNotice(
                        owner_id=message.from_user.id,
                        message_id=job.status_message_id,
                        job=job,
                    ),
                    force=True,
                )
                if job.status_message_id != pending.message_id:
                    await pending.delete()
                return
            screen = job_screen(job)
        except DownloadRequestFailed as error:
            screen = Screen(error_text(str(error)), home_screen().buttons)
        await pending.edit_text(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )

    async def jobs(self, message: Message):
        if not message.from_user:
            return
        try:
            page = await self.requests.page(message.from_user.id, 0)
            screen = history_screen(page)
            await message.answer(
                screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
            )
        except DownloadRequestFailed as error:
            await message.answer(error_text(str(error)))

    async def usage(self, message: Message):
        if not message.from_user:
            return
        try:
            quota = await self.requests.usage(message.from_user.id)
            screen = usage_screen(quota)
            await message.answer_photo(
                artwork("complete"),
                caption=screen.text,
                parse_mode="HTML",
                reply_markup=keyboard(screen),
            )
        except DownloadRequestFailed as error:
            await message.answer(error_text(str(error)))

    async def menu(self, callback: CallbackQuery):
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        action = (callback.data or "").partition(":")[2]
        try:
            if action == "new":
                await callback.message.answer(
                    "لینک ویدیو، آهنگ یا مجموعه را بفرست.",
                    reply_markup=ForceReply(
                        selective=True,
                        input_field_placeholder="لینک را اینجا بفرست",
                    ),
                )
                return
            if action == "jobs":
                page = await self.requests.page(callback.from_user.id, 0)
                screen = history_screen(page)
            elif action == "usage":
                quota = await self.requests.usage(callback.from_user.id)
                screen = usage_screen(quota)
            elif action == "help":
                screen = help_screen()
            else:
                screen = home_screen()
            await callback.message.answer(
                screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
            )
        except DownloadRequestFailed as error:
            await callback.message.answer(error_text(str(error)))

    async def history(self, callback: CallbackQuery):
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        try:
            offset = int((callback.data or "").partition(":")[2])
            page = await self.requests.page(callback.from_user.id, offset)
            screen = history_screen(page)
            await edit_screen(callback.message, screen)
        except (ValueError, DownloadRequestFailed) as error:
            await callback.message.answer(error_text(str(error)))

    async def detail(self, callback: CallbackQuery):
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        try:
            id = str(UUID((callback.data or "").partition(":")[2]))
            job = await self.requests.get(callback.from_user.id, id)
            screen = job_screen(job)
            await edit_screen(callback.message, screen)
        except (ValueError, DownloadRequestFailed) as error:
            await callback.message.answer(error_text(str(error)))

    async def cancel(self, callback: CallbackQuery):
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        try:
            id = str(UUID((callback.data or "").partition(":")[2]))
            await self.requests.cancel(callback.from_user.id, id)
            job = await self.requests.get(callback.from_user.id, id)
            screen = job_screen(job)
            await edit_screen(callback.message, screen)
        except (ValueError, DownloadRequestFailed) as error:
            await callback.message.answer(error_text(str(error)))
