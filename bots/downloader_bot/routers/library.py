from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ForceReply, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen, navigate_screen
from downloader_bot.infra.telegram import keyboard
from downloader_bot.interfaces import (
    IDownloadRequests,
    IPlaylistRequests,
    IProgressMessages,
)
from downloader_bot.presentation import error_screen, job_screen
from downloader_bot.presentation_library import (
    library_playlist_picker,
    library_screen,
)
from downloader_bot.presentation_playlists import playlist_screen
from downloader_contracts.api import ProgressNotice


class LibraryState(StatesGroup):
    search = State()
    destination = State()
    title = State()


class LibraryUpdates:
    def __init__(
        self,
        downloads: IDownloadRequests,
        playlists: IPlaylistRequests,
        progress: IProgressMessages,
    ):
        self.downloads, self.playlists, self.progress = (
            downloads,
            playlists,
            progress,
        )
        self.router = Router(name="personal-library")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.open, Command("library"))
        self.router.message.register(
            self.search_input,
            StateFilter(LibraryState.search),
            F.text,
            ~F.text.startswith("/"),
        )
        self.router.message.register(
            self.new_playlist,
            StateFilter(LibraryState.title),
            F.text,
            ~F.text.startswith("/"),
        )
        self.router.callback_query.register(
            self.action, F.data.startswith("lib:")
        )

    async def open(
        self,
        message: Message,
        state: FSMContext,
        command: CommandObject,
    ) -> None:
        await state.clear()
        term = (command.args or "").strip()[:80]
        await self.show(message, state, term)

    async def show(
        self,
        message: Message,
        state: FSMContext,
        term: str,
        offset: int = 0,
        owner: int | None = None,
    ) -> None:
        if message.from_user is None:
            return
        try:
            page = await self.downloads.library(
                owner if owner is not None else message.from_user.id,
                term,
                offset,
            )
            await state.set_data({"term": term})
            await answer_screen(message, library_screen(page, term))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def new_playlist(self, message: Message, state: FSMContext) -> None:
        if message.from_user is None or message.text is None:
            return
        data = await state.get_data()
        if (
            message.reply_to_message is None
            or message.reply_to_message.message_id != data.get("prompt")
        ):
            await message.answer(
                "نام پلی‌لیست را در پاسخ به پیام درخواست نام بفرست."
            )
            return
        try:
            owner = message.from_user.id
            value = await self.playlists.create(
                owner, message.message_id, message.text
            )
            updated = await self.playlists.add_library_item(
                owner,
                str(value.id),
                str(UUID(data["item_id"])),
                value.revision,
            )
            await state.clear()
            await answer_screen(message, playlist_screen(updated))
        except (DownloadRequestFailed, ValueError) as error:
            await answer_screen(message, error_screen(str(error)))

    async def search_input(self, message: Message, state: FSMContext) -> None:
        if message.from_user is None or message.text is None:
            return
        data = await state.get_data()
        if (
            message.reply_to_message is None
            or message.reply_to_message.message_id != data.get("prompt")
        ):
            await message.answer("به پیام درخواست جست‌وجو پاسخ بده.")
            return
        await state.set_state(None)
        await self.show(message, state, message.text.strip()[:80])

    async def action(self, callback: CallbackQuery, state: FSMContext) -> None:
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            return
        parts = (callback.data or "").split(":")
        data = await state.get_data()
        term = str(data.get("term") or "")[:80]
        owner = callback.from_user.id
        try:
            if parts[1] == "open":
                await state.clear()
                await self.show(message, state, "", owner=owner)
                return
            if parts[1] == "search":
                prompt = await message.answer(
                    "نام آهنگ یا بخشی از عنوان را بفرست.",
                    reply_markup=ForceReply(selective=True),
                )
                await state.set_state(LibraryState.search)
                await state.set_data(
                    {"term": term, "prompt": prompt.message_id}
                )
                return
            if parts[1] == "back":
                page = await self.downloads.library(owner, term, 0)
                await state.set_state(None)
                await navigate_screen(message, library_screen(page, term))
                return
            if parts[1] == "page" and len(parts) == 3:
                offset = int(parts[2])
                page = await self.downloads.library(owner, term, offset)
                await navigate_screen(message, library_screen(page, term))
                return
            if parts[1] == "add" and len(parts) == 3:
                item_id = str(UUID(parts[2]))
                values = await self.playlists.list(owner)
                if not values:
                    prompt = await message.answer(
                        "🎶 نام اولین پلی‌لیستت را بفرست؛ "
                        "این فایل هم به آن اضافه می‌شود.",
                        reply_markup=ForceReply(selective=True),
                    )
                    await state.set_state(LibraryState.title)
                    await state.set_data(
                        {"item_id": item_id, "prompt": prompt.message_id}
                    )
                    return
                await state.set_state(LibraryState.destination)
                await state.set_data({"term": term, "item_id": item_id})
                await navigate_screen(message, library_playlist_picker(values))
                return
            if parts[1] == "into" and len(parts) == 3:
                if await state.get_state() != LibraryState.destination.state:
                    return
                playlist_id = str(UUID(parts[2]))
                item_id = str(UUID(str(data.get("item_id") or "")))
                playlist = await self.playlists.get(owner, playlist_id)
                updated = await self.playlists.add_library_item(
                    owner, playlist_id, item_id, playlist.revision
                )
                await state.set_state(None)
                await navigate_screen(message, playlist_screen(updated))
                return
            if parts[1] == "get" and len(parts) == 3:
                item_id = str(UUID(parts[2]))
                pending = await message.answer(
                    "⏳ فایل برای دریافت دوباره آماده می‌شود…"
                )
                try:
                    job = await self.downloads.replay(
                        owner, item_id, callback.id, pending.message_id
                    )
                except DownloadRequestFailed as error:
                    screen = error_screen(str(error))
                    await pending.edit_text(
                        screen.text,
                        parse_mode="HTML",
                        reply_markup=keyboard(screen),
                    )
                    return
                if job.status_message_id is not None:
                    await self.progress.update(
                        ProgressNotice(
                            owner_id=owner,
                            message_id=job.status_message_id,
                            job=job,
                        ),
                        force=True,
                    )
                    if job.status_message_id != pending.message_id:
                        await pending.delete()
                else:
                    await pending.edit_text(job_screen(job).text)
        except DownloadRequestFailed as error:
            await navigate_screen(message, error_screen(str(error)))
        except (ValueError, IndexError):
            await navigate_screen(message, error_screen("not_found"))
