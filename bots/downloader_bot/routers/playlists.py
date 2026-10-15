from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ForceReply, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.interfaces import IPlaylistRequests, IProgressMessages
from downloader_bot.presentation import error_screen
from downloader_bot.presentation_playlists import (
    playlist_delete_screen,
    playlist_entry_screen,
    playlist_screen,
    playlists_screen,
)
from downloader_contracts.api import ProgressNotice


class PlaylistInputState(StatesGroup):
    title = State()
    links = State()
    rename = State()


class PlaylistUpdates:
    def __init__(
        self, requests: IPlaylistRequests, progress: IProgressMessages
    ):
        self.requests, self.progress = requests, progress
        self.router = Router(name="personal-playlists")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.list, Command("playlists"))
        self.router.callback_query.register(
            self.callback,
            F.data.startswith("pl:") | (F.data == "menu:playlists"),
        )
        self.router.message.register(
            self.input,
            StateFilter(PlaylistInputState),
            F.text,
            ~F.text.startswith("/"),
        )

    async def list(self, message: Message, state: FSMContext):
        await state.clear()
        if message.from_user is not None:
            try:
                await answer_screen(
                    message,
                    playlists_screen(
                        await self.requests.list(message.from_user.id)
                    ),
                )
            except DownloadRequestFailed as error:
                await answer_screen(message, error_screen(str(error)))

    async def prompt(
        self,
        message: Message,
        state: FSMContext,
        mode: State,
        text: str,
        **data,
    ):
        prompt = await message.answer(
            text, parse_mode="HTML", reply_markup=ForceReply(selective=True)
        )
        await state.set_state(mode)
        await state.set_data({**data, "prompt_id": prompt.message_id})

    async def input(self, message: Message, state: FSMContext):
        if message.from_user is None or message.text is None:
            return
        data = await state.get_data()
        if (
            message.reply_to_message is None
            or message.reply_to_message.message_id != data.get("prompt_id")
        ):
            await message.answer(
                "برای ادامه، به آخرین پیامِ درخواست اسم یا لینک پاسخ بده.\n"
                "برای برگشت /playlists را بزن."
            )
            return
        try:
            mode = await state.get_state()
            if mode == PlaylistInputState.title.state:
                value = await self.requests.create(
                    message.from_user.id, message.message_id, message.text
                )
            elif mode == PlaylistInputState.links.state:
                value = await self.requests.add(
                    message.from_user.id,
                    data["id"],
                    data["revision"],
                    message.text,
                )
            else:
                title = " ".join(message.text.split())
                if not 1 <= len(title) <= 80:
                    raise DownloadRequestFailed("invalid_playlist_title")
                value = await self.requests.change(
                    message.from_user.id,
                    data["id"],
                    "rename",
                    {"revision": data["revision"], "title": title},
                )
            await state.clear()
            await answer_screen(message, playlist_screen(value))
        except DownloadRequestFailed as error:
            if str(error) in {"playlist_changed", "playlist_not_found"}:
                await state.clear()
            await answer_screen(message, error_screen(str(error)))

    async def callback(self, callback: CallbackQuery, state: FSMContext):
        await callback.answer()
        if not isinstance(callback.message, Message):
            return
        message = callback.message
        owner = callback.from_user.id
        parts = (callback.data or "").split(":")
        action = "list" if parts[0] == "menu" else parts[1]
        try:
            await state.clear()
            if action == "new":
                await self.prompt(
                    message,
                    state,
                    PlaylistInputState.title,
                    "🎶 <b>اسم پلی‌لیستت چیست؟</b>\n"
                    "مثلاً «موسیقیِ سفر» یا «ویدیوهای محبوبم».\n"
                    "به همین پیام پاسخ بده؛ تا ۸۰ کاراکتر.",
                )
                return
            if action == "list":
                screen = playlists_screen(await self.requests.list(owner))
            elif action == "retry":
                job_id = str(UUID(parts[2]))
                pending = await message.answer(
                    "↻ اعضای ناموفق در صف تلاش دوباره قرار می‌گیرند…"
                )
                try:
                    job = await self.requests.retry_failed(
                        owner, job_id, callback.id, pending.message_id
                    )
                except DownloadRequestFailed:
                    await pending.delete()
                    raise
                if job.status_message_id is not None:
                    await self.progress.update(
                        ProgressNotice(
                            owner_id=owner,
                            message_id=job.status_message_id,
                            job=job,
                        ),
                        force=True,
                    )
                    if pending.message_id != job.status_message_id:
                        await pending.delete()
                return
            else:
                id = str(UUID(parts[2]))
                value = await self.requests.get(owner, id)
                if action in {"get", "page"}:
                    screen = playlist_screen(
                        value, int(parts[3]) if action == "page" else 0
                    )
                else:
                    revision = int(parts[3])
                    if value.revision != revision:
                        raise DownloadRequestFailed("playlist_changed")
                    if action in {"add", "rename"}:
                        await self.prompt(
                            message,
                            state,
                            PlaylistInputState.links
                            if action == "add"
                            else PlaylistInputState.rename,
                            (
                                "🔗 <b>لینک‌ها را اضافه کن</b>\n"
                                "لینک هر آهنگ یا ویدیو را در یک خط بفرست.\n"
                                "لینک تکی؛ نه آلبوم یا مجموعهٔ دیگر.\n"
                                "ترتیب خط‌ها حفظ می‌شود.\n"
                                "به همین پیام پاسخ بده."
                            )
                            if action == "add"
                            else (
                                "✎ <b>اسم جدید پلی‌لیست</b>\n"
                                "به همین پیام پاسخ بده؛ تا ۸۰ کاراکتر."
                            ),
                            id=id,
                            revision=revision,
                        )
                        return
                    if action == "entry":
                        screen = playlist_entry_screen(value, int(parts[4]))
                    elif action == "confirm":
                        screen = playlist_delete_screen(value)
                    elif action == "delete":
                        await self.requests.delete(owner, id, revision)
                        screen = playlists_screen(
                            await self.requests.list(owner)
                        )
                    elif action in {"up", "down", "remove"}:
                        position = int(parts[4])
                        change = {"revision": revision}
                        if action == "remove":
                            route = f"remove/{position}"
                        else:
                            route = "move"
                            change.update(
                                position=position,
                                target=position
                                + (-1 if action == "up" else 1),
                            )
                        value = await self.requests.change(
                            owner, id, route, change
                        )
                        screen = playlist_screen(value, position // 10 * 10)
                    elif action == "download":
                        pending = await message.answer(
                            "🎶 <b>پلی‌لیستت در صف دریافت است</b>\n"
                            "⏳ فایل‌ها به‌ترتیب آماده می‌شوند.",
                            parse_mode="HTML",
                        )
                        try:
                            job = await self.requests.download(
                                owner,
                                id,
                                revision,
                                callback.id,
                                pending.message_id,
                            )
                        except DownloadRequestFailed:
                            await pending.delete()
                            raise
                        if job.status_message_id is not None:
                            await self.progress.update(
                                ProgressNotice(
                                    owner_id=owner,
                                    message_id=job.status_message_id,
                                    job=job,
                                ),
                                force=True,
                            )
                            if pending.message_id != job.status_message_id:
                                await pending.delete()
                        return
                    elif action == "new":
                        pending = await message.answer(
                            "🆕 اعضای دریافت‌نشده در صف قرار می‌گیرند…"
                        )
                        try:
                            job = await self.requests.download_new(
                                owner,
                                id,
                                revision,
                                callback.id,
                                pending.message_id,
                            )
                        except DownloadRequestFailed:
                            await pending.delete()
                            raise
                        if job.status_message_id is not None:
                            await self.progress.update(
                                ProgressNotice(
                                    owner_id=owner,
                                    message_id=job.status_message_id,
                                    job=job,
                                ),
                                force=True,
                            )
                            if pending.message_id != job.status_message_id:
                                await pending.delete()
                        return
                    else:
                        raise DownloadRequestFailed("playlist_not_found")
            await edit_screen(message, screen)
        except (DownloadRequestFailed, ValueError, IndexError) as error:
            await answer_screen(
                message,
                error_screen(
                    str(error)
                    if isinstance(error, DownloadRequestFailed)
                    else "playlist_not_found"
                ),
            )
