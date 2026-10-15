import re
from uuid import UUID

from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ForceReply, Message
from pydantic import ValidationError

from downloader_bot.app.sharing import IShareRequests
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.interfaces import IProgressMessages
from downloader_bot.presentation import error_screen
from downloader_bot.presentation_sharing import (
    published_share,
    share_controls,
    shared_screen,
)
from downloader_contracts.api import ProgressNotice
from downloader_contracts.playlists import (
    PlaylistAdd,
    PlaylistDownload,
    PlaylistShareUpdate,
)


class SharedInput(StatesGroup):
    links = State()


class SharingUpdates:
    def __init__(
        self,
        requests: IShareRequests,
        progress: IProgressMessages,
        bot_id: int,
    ):
        self.requests, self.progress, self.bot_id = requests, progress, bot_id
        self.router = Router(name="playlist-sharing")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(
            self.start,
            CommandStart(deep_link=True),
            F.text.regexp(r"^/start(?:@\w+)? share_[0-9a-f]{32}$"),
        )
        self.router.callback_query.register(
            self.owner_action, F.data.startswith("sh:")
        )
        self.router.callback_query.register(
            self.viewer_action, F.data.startswith("sv:")
        )
        self.router.message.register(
            self.add_links,
            StateFilter(SharedInput.links),
            F.text,
            ~F.text.startswith("/"),
        )

    async def start(
        self, message: Message, state: FSMContext, command: CommandObject
    ) -> None:
        if message.from_user is None or command.args is None:
            return
        await state.clear()
        token = command.args.removeprefix("share_")
        try:
            value = await self.requests.shared_view(
                message.from_user.id, token
            )
            await answer_screen(message, shared_screen(value, token))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))

    async def owner_action(self, callback: CallbackQuery) -> None:
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            return
        try:
            _, action, raw_id = (callback.data or "").split(":")
            id = str(UUID(raw_id))
            owner = callback.from_user.id
            if action == "open":
                screen = share_controls(id)
            elif action == "revoke":
                await self.requests.share_revoke(owner, id)
                await message.answer("🔒 لینک اشتراک لغو شد.")
                screen = share_controls(id)
            elif action in {"read", "add"}:
                value = await self.requests.share_publish(
                    owner, id, PlaylistShareUpdate(allow_add=action == "add")
                )
                if message.bot is None:
                    return
                me = await message.bot.get_me()
                if me.username is None:
                    return
                screen = published_share(id, value, me.username)
            else:
                return
            await edit_screen(message, screen)
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))
        except ValueError:
            await answer_screen(message, error_screen("playlist_not_found"))

    async def viewer_action(
        self, callback: CallbackQuery, state: FSMContext
    ) -> None:
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            return
        try:
            _, action, token, raw_revision = (callback.data or "").split(":")
            if not re.fullmatch(r"[0-9a-f]{32}", token):
                return
            revision = int(raw_revision)
            owner = callback.from_user.id
            value = await self.requests.shared_view(owner, token)
            if revision != value.playlist.revision:
                raise DownloadRequestFailed("playlist_changed")
            await state.clear()
            if action == "add":
                if not value.can_add:
                    raise DownloadRequestFailed("playlist_add_forbidden")
                prompt = await message.answer(
                    "＋ لینک هر آهنگ یا ویدیو را در یک خط بفرست.\n"
                    "به همین پیام پاسخ بده.",
                    reply_markup=ForceReply(selective=True),
                )
                await state.set_state(SharedInput.links)
                await state.set_data(
                    {
                        "token": token,
                        "revision": revision,
                        "prompt": prompt.message_id,
                    }
                )
            elif action == "get":
                pending = await message.answer(
                    "⏳ اعضای پلی‌لیست در صف دریافت…"
                )
                job = await self.requests.shared_download(
                    owner,
                    token,
                    PlaylistDownload(
                        revision=revision,
                        request_key=f"tg:shared:{self.bot_id}:{callback.id}",
                        status_message_id=pending.message_id,
                    ),
                )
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
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))
        except (ValueError, ValidationError):
            await answer_screen(message, error_screen("playlist_not_found"))

    async def add_links(self, message: Message, state: FSMContext) -> None:
        if message.from_user is None or message.text is None:
            return
        data = await state.get_data()
        if (
            message.reply_to_message is None
            or message.reply_to_message.message_id != data.get("prompt")
        ):
            await message.answer(
                "به پیام درخواست لینک پاسخ بده؛ برای برگشت /start را بزن."
            )
            return
        try:
            lines = [
                line.strip()
                for line in message.text.splitlines()
                if line.strip()
            ]
            if (
                not lines
                or len(lines) > 50
                or any(
                    not re.fullmatch(r"https?://[^\s<>]{1,2040}", line)
                    for line in lines
                )
            ):
                raise DownloadRequestFailed("playlist_links_required")
            body = PlaylistAdd(revision=data["revision"], urls=lines)
            value = await self.requests.shared_add(
                message.from_user.id, data["token"], body
            )
            await state.clear()
            await answer_screen(message, shared_screen(value, data["token"]))
        except DownloadRequestFailed as error:
            await answer_screen(message, error_screen(str(error)))
        except ValidationError:
            await answer_screen(
                message, error_screen("playlist_links_required")
            )
