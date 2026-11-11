from uuid import UUID, uuid4

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from downloader_bot.app.preferences import IPreferenceRequests
from downloader_bot.app.reminders import IReminderRequests
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.links import message_links
from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.infra.telegram import keyboard
from downloader_bot.interfaces import (
    IDownloadRequests,
    IMembershipChecks,
    IProgressMessages,
)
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
from downloader_contracts.preferences import MediaMode
from downloader_contracts.quality import DownloadProfile


class Updates:
    def __init__(
        self,
        requests: IDownloadRequests,
        progress: IProgressMessages,
        preferences: IPreferenceRequests | None = None,
        reminders: IReminderRequests | None = None,
        access: IMembershipChecks | None = None,
    ):
        self.access = access
        self.reminders = reminders
        self.requests = requests
        self.progress = progress
        self.preferences = preferences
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
        self.router.callback_query.register(
            self.select, F.data.startswith("dlq:")
        )
        self.router.message.register(self.link, F.text)

    async def start(self, message: Message, state: FSMContext):
        await state.clear()
        if message.from_user:
            await self.register_reminders(message.from_user.id)
        await answer_screen(message, home_screen())

    async def help(self, message: Message, state: FSMContext):
        await state.clear()
        await answer_screen(message, help_screen())

    async def about(self, message: Message, state: FSMContext):
        await state.clear()
        await answer_screen(message, about_screen())

    async def link(self, message: Message, state: FSMContext):
        if not message.from_user or not message.text:
            return
        entities = [
            entity.url
            if entity.type == "text_link"
            else entity.extract_from(message.text)
            for entity in message.entities or []
            if entity.type in {"url", "text_link"}
        ]
        urls = message_links(message.text, [url for url in entities if url])
        if len(urls) != 1:
            await answer_screen(message, error_screen("single_link_required"))
            return
        await self.offer(message, state, urls[0], message.message_id)

    async def offer(
        self,
        message: Message,
        state: FSMContext,
        url: str,
        source_message: int | None = None,
    ):
        try:
            if self.access is not None:
                result = await self.access.download_access(message.chat.id)
                if result.status not in {"member", "not_required"}:
                    await answer_screen(
                        message,
                        error_screen(
                            "membership_unavailable"
                            if result.status == "unavailable"
                            else "membership_required"
                        ),
                    )
                    return
            media = await self.requests.media_options(url)
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))
            return
        await self.register_reminders(message.chat.id)
        nonce = uuid4().hex[:12]
        options = [
            ("⚡ پیش‌فرض من", "saved"),
            ("🎬 تا ۳۶۰p", "v360"),
            ("🎬 تا ۴۸۰p", "v480"),
            ("🎬 تا ۷۲۰p", "v720"),
            ("🎬 تا ۱۰۸۰p", "v1080"),
            ("🎵 MP3 · 128", "a128"),
            ("🎵 MP3 · 192", "a192"),
            ("🎵 MP3 · 320", "a320"),
        ]
        if media.kind == "audio":
            options[0] = ("⭐ پیشنهادی · MP3 192", "saved")
        elif media.kind == "image":
            options[0] = ("🖼 دریافت تصویر", "saved")
        buttons = [
            InlineKeyboardButton(
                text=label, callback_data=f"dlq:{nonce}:{profile}"
            )
            for label, profile in options
            if profile == "saved" or profile in media.profiles
        ]
        description = {
            "audio": "🎵 <b>کیفیت آهنگ را انتخاب کن</b>\n\n"
            "خروجی MP3 · پیشنهاد: ۱۹۲ kbps\n"
            "۳۲۰ فقط وقتی منبع کیفیت کافی داشته باشد بهتر است.",
            "image": (
                "🖼 <b>دریافت تصویر</b>\n\n"
                "تصویر با کیفیت موجود منبع دریافت می‌شود."
            ),
        }.get(
            media.kind,
            "🦋 <b>چطور دریافتش می‌کنی؟</b>\n\n"
            "🎬 ویدیو: MP4 تا سقف کیفیت موجود منبع\n"
            "🎵 فقط صدا: MP3 با نرخ ۱۲۸، ۱۹۲ یا ۳۲۰ kbps",
        )
        pending = await message.reply(
            description,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    buttons[:1],
                    *[buttons[i : i + 2] for i in range(1, len(buttons), 2)],
                ]
            ),
        )
        await state.clear()
        await state.update_data(
            nonce=nonce,
            profiles=[profile.value for profile in media.profiles],
            recommended=media.recommended.value,
            kind=media.kind,
            url=url,
            source_message=source_message or pending.message_id,
            card=pending.message_id,
        )

    async def select(self, callback: CallbackQuery, state: FSMContext):
        await callback.answer()
        pending = callback.message
        if (
            not isinstance(pending, Message)
            or pending.chat.id != callback.from_user.id
        ):
            return
        data = await state.get_data()
        parts = (callback.data or "").split(":")
        if (
            len(parts) != 3
            or data.get("nonce") != parts[1]
            or data.get("card") != pending.message_id
        ):
            await pending.answer(
                "این انتخاب منقضی شده؛ لینک را دوباره بفرست 🦋"
            )
            return
        try:
            if parts[2] == "saved":
                profile = DownloadProfile.AUTO
                if data.get("kind") in {"audio", "image"}:
                    profile = DownloadProfile(data["recommended"])
                elif self.preferences is not None:
                    preference = await self.preferences.preferences(
                        callback.from_user.id
                    )
                    if preference.mode == MediaMode.AUDIO:
                        profile = DownloadProfile.AUDIO_192
                    elif preference.max_height is not None:
                        profile = DownloadProfile(
                            f"v{int(preference.max_height)}"
                        )
            else:
                profile = DownloadProfile(parts[2])
            if profile.value not in data.get("profiles", []):
                raise ValueError("invalid_request")
        except (ValueError, DownloadRequestFailed):
            await answer_screen(pending, error_screen("invalid_request"))
            return
        await pending.edit_text(
            "🔎 <b>انتخابت ثبت شد</b>\nدر حال آماده‌کردن دانلود…",
            parse_mode="HTML",
        )
        try:
            job = await self.requests.submit(
                callback.from_user.id,
                int(data["source_message"]),
                data["url"],
                pending.message_id,
                profile,
            )
            if job.status_message_id is not None:
                await self.progress.update(
                    ProgressNotice(
                        owner_id=callback.from_user.id,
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

    async def register_reminders(self, owner: int):
        if self.reminders is not None:
            try:
                await self.reminders.register_reminders(owner)
            except DownloadRequestFailed:
                pass
