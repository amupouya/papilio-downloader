from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.infra.telegram import keyboard
from downloader_bot.interfaces import IDownloadRequests, IProgressMessages
from downloader_bot.presentation import (
    about_screen,
    error_screen,
    help_screen,
    history_screen,
    home_screen,
    job_screen,
    new_download_screen,
    source_report_screen,
    usage_screen,
)
from downloader_bot.resources import mascot
from downloader_contracts.api import ProgressNotice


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
        self.router.message.register(self.about, Command("about"))
        self.router.message.register(self.jobs, Command("jobs"))
        self.router.message.register(self.usage, Command("usage"))
        self.router.message.register(self.stats, Command("stats"))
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

    async def start(self, message: Message, state: FSMContext):
        await state.clear()
        await answer_screen(message, home_screen())

    async def help(self, message: Message, state: FSMContext):
        await state.clear()
        await answer_screen(message, help_screen())

    async def about(self, message: Message, state: FSMContext):
        await state.clear()
        await answer_screen(message, about_screen())

    async def link(self, message: Message):
        if not message.from_user or not message.text:
            return
        pending = await message.reply(
            "🔎 <b>لینکت رسید</b>\nدر حال بررسی و آماده‌کردن دانلود…",
            parse_mode="HTML",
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
            screen = error_screen(str(error))
        await pending.edit_text(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )

    async def jobs(self, message: Message, state: FSMContext):
        await state.clear()
        if not message.from_user:
            return
        try:
            page = await self.requests.page(message.from_user.id, 0)
            screen = history_screen(page)
            await answer_screen(message, screen)
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def usage(self, message: Message, state: FSMContext):
        await state.clear()
        if not message.from_user:
            return
        try:
            quota = await self.requests.usage(message.from_user.id)
            screen = usage_screen(quota)
            await answer_screen(message, screen)
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def stats(self, message: Message, state: FSMContext):
        await state.clear()
        if not message.from_user:
            return
        try:
            report = await self.requests.source_report(message.from_user.id)
            await answer_screen(message, source_report_screen(report))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def menu(self, callback: CallbackQuery, state: FSMContext):
        await state.clear()
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        action = (callback.data or "").partition(":")[2]
        try:
            if action == "mascot":
                await callback.message.answer_sticker(mascot(), emoji="🦋")
                return
            if action == "new":
                screen = new_download_screen()
            elif action == "jobs":
                page = await self.requests.page(callback.from_user.id, 0)
                screen = history_screen(page)
            elif action == "usage":
                quota = await self.requests.usage(callback.from_user.id)
                screen = usage_screen(quota)
            elif action == "stats":
                report = await self.requests.source_report(
                    callback.from_user.id
                )
                screen = source_report_screen(report)
            elif action == "help":
                screen = help_screen()
            elif action == "about":
                screen = about_screen()
            else:
                screen = home_screen()
            if callback.message.photo:
                await edit_screen(callback.message, screen)
            else:
                # Keep durable download cards available to progress updates.
                await answer_screen(callback.message, screen)
        except DownloadRequestFailed as error:
            await answer_screen(callback.message, error_screen(str(error)))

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
            await answer_screen(callback.message, error_screen(str(error)))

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
            await answer_screen(callback.message, error_screen(str(error)))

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
            await answer_screen(callback.message, error_screen(str(error)))
