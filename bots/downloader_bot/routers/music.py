from uuid import UUID, uuid4

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.screens import Button, Screen
from downloader_bot.infra.screens import answer_screen
from downloader_bot.infra.telegram import keyboard
from downloader_bot.interfaces import IDownloadRequests, IProgressMessages
from downloader_bot.music_interfaces import (
    IMusicCards,
    IMusicSamples,
    MusicBackend,
)
from downloader_bot.presentation import error_screen
from downloader_bot.presentation_music import (
    lyrics_screen,
    music_home,
    music_prompt,
    music_results,
    track_text,
)
from downloader_contracts.api import ProgressNotice
from downloader_contracts.music import (
    LyricsQuery,
    LyricsView,
    MusicResults,
    MusicTrack,
    RecognitionCreate,
    RecognitionNotice,
    RecognitionView,
)


class MusicInput(StatesGroup):
    listen = State()
    search = State()


class MusicUpdates:
    def __init__(
        self,
        remote: MusicBackend,
        downloads: IDownloadRequests,
        progress: IProgressMessages,
        bot_id: int,
        cards: IMusicCards,
        samples: IMusicSamples,
        recognition_enabled: bool = True,
    ):
        self.remote, self.downloads, self.progress, self.bot_id = (
            remote,
            downloads,
            progress,
            bot_id,
        )
        self.recognition_enabled = recognition_enabled
        self.samples = samples
        self.cards = cards
        self.router = Router(name="music-discovery")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(
            self.open, Command("music", "recognize", "lyrics")
        )
        self.router.message.register(
            self.upload,
            F.audio
            | F.voice
            | F.video
            | F.video_note
            | (F.document.mime_type.startswith("audio/"))
            | (F.document.mime_type.startswith("video/")),
        )
        self.router.message.register(
            self.input,
            StateFilter(MusicInput.listen, MusicInput.search),
            F.text,
            ~F.text.startswith("/"),
        )
        self.router.callback_query.register(
            self.action, F.data.startswith("mu:")
        )

    def key(self, kind: str, value: int | str) -> str:
        return f"tg:music:{kind}:{self.bot_id}:{value}"

    async def display_pending(
        self, owner: int, message: Message, result: RecognitionView
    ):
        target = result.status_message_id or message.message_id
        await self.cards.show(
            RecognitionNotice(owner_id=owner, message_id=target, result=result)
        )
        if target != message.message_id:
            await message.delete()

    async def open(
        self, message: Message, state: FSMContext, command: CommandObject
    ):
        await state.clear()
        if command.command == "recognize" and not self.recognition_enabled:
            await answer_screen(message, error_screen("recognition_disabled"))
            return
        if command.command == "recognize":
            await state.set_state(MusicInput.listen)
        else:
            await state.set_state(MusicInput.search)
        if command.args:
            await self.query(message, state, command.args.strip())
        else:
            await answer_screen(
                message,
                music_home(self.recognition_enabled)
                if command.command == "music"
                else music_prompt(command.command == "recognize"),
            )

    async def input(self, message: Message, state: FSMContext):
        await self.query(message, state, message.text or "")

    async def query(self, message: Message, state: FSMContext, text: str):
        if message.from_user is None:
            return
        try:
            if text.strip().startswith(("https://", "http://")):
                if not self.recognition_enabled:
                    raise DownloadRequestFailed("recognition_disabled")
                pending = await message.answer(
                    "🎧 در حال آماده‌کردن شناسایی آهنگ…"
                )
                result = await self.remote.recognize(
                    message.from_user.id,
                    RecognitionCreate(
                        request_key=self.key("link", message.message_id),
                        url=text.strip(),
                        status_message_id=pending.message_id,
                    ),
                )
                await self.display_pending(
                    message.from_user.id, pending, result
                )
            else:
                result = await self.remote.music_search(text.strip()[:200])
                await self.show_results(message, state, result)
        except (DownloadRequestFailed, ValueError) as error:
            await answer_screen(message, error_screen(str(error)))

    async def show_results(
        self,
        message: Message,
        state: FSMContext,
        result: MusicResults,
    ):
        session = uuid4().hex[:8]
        await state.set_data(
            {
                "music_session": session,
                "music_results": result.model_dump(),
            }
        )
        await state.set_state(None)
        screen = music_results(result, session)
        await message.answer(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )

    async def upload(self, message: Message, state: FSMContext):
        if not self.recognition_enabled:
            await answer_screen(message, error_screen("recognition_disabled"))
            return
        media = (
            message.audio
            or message.voice
            or message.video
            or message.video_note
            or message.document
        )
        if message.from_user is None or media is None or message.bot is None:
            return
        pending = await message.answer(
            "🎧 در حال دریافت نمونه و پیدا کردن آهنگ…"
        )
        try:
            async with self.samples.file(
                media.file_id, media.file_size
            ) as path:
                result = await self.remote.recognize_file(
                    message.from_user.id,
                    path,
                    self.key("upload", message.message_id),
                    pending.message_id,
                )
            await self.display_pending(message.from_user.id, pending, result)
            return
        except DownloadRequestFailed as error:
            screen = error_screen(str(error))
        except TimeoutError:
            screen = error_screen("recognition_unavailable")
        await pending.edit_text(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )

    async def show_lyrics(
        self, message: Message, state: FSMContext, track: MusicTrack
    ):
        lyrics = await self.remote.lyrics(
            LyricsQuery(
                title=track.title[:200],
                artist=track.artist[:200],
                duration=track.duration,
            )
        )
        session = uuid4().hex[:8]
        await state.update_data(
            lyrics_session=session, lyrics=lyrics.model_dump()
        )
        screen = lyrics_screen(lyrics, session)
        await message.answer(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )

    async def find_sources(
        self, message: Message, owner: int, track: MusicTrack, callback_id: str
    ):
        pending = await message.answer(
            "🎧 در حال جست‌وجوی نسخه‌های قابل دریافت…"
        )
        result = await self.remote.music_sources(
            owner,
            f"{track.artist} {track.title}"[:200],
            self.key("sources", callback_id),
            pending.message_id,
        )
        await self.display_pending(owner, pending, result)

    async def action(self, callback: CallbackQuery, state: FSMContext):
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            return
        parts = (callback.data or "").split(":")
        owner = callback.from_user.id
        try:
            action = parts[1]
            if action in {"find", "job"} and not self.recognition_enabled:
                raise DownloadRequestFailed("recognition_disabled")
            if action in {"home", "find", "search"}:
                await state.clear()
                await state.set_state(
                    MusicInput.listen
                    if action == "find"
                    else MusicInput.search
                )
                await answer_screen(
                    message,
                    music_home(self.recognition_enabled)
                    if action == "home"
                    else music_prompt(action == "find"),
                )
                return
            if action == "job":
                pending = await message.answer(
                    "🎧 در حال آماده‌کردن شناسایی آهنگ…"
                )
                result = await self.remote.recognize_job(
                    owner,
                    str(UUID(parts[2])),
                    self.key("job", callback.id),
                    pending.message_id,
                )
                await self.display_pending(owner, pending, result)
                return
            if action == "source":
                result = await self.remote.recognition(
                    owner, str(UUID(parts[2]))
                )
                index = int(parts[3])
                if result.status != "matched" or not 0 <= index < len(
                    result.matches
                ):
                    raise ValueError("invalid_music_selection")
                track = result.matches[index]
                if track.url is None:
                    raise ValueError("invalid_music_selection")
                pending = await message.answer(
                    "⬇️ فایل برای دریافت آماده می‌شود…"
                )
                job = await self.downloads.submit(
                    owner,
                    f"music:{callback.id}",
                    track.url,
                    pending.message_id,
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
                    if job.status_message_id != pending.message_id:
                        await pending.delete()
                return
            if action in {"result", "lyrics", "sources"}:
                result = await self.remote.recognition(
                    owner, str(UUID(parts[2]))
                )
                if action == "result" or result.track is None:
                    await self.cards.show(
                        RecognitionNotice(
                            owner_id=owner,
                            message_id=message.message_id,
                            result=result,
                        )
                    )
                elif action == "lyrics":
                    await self.show_lyrics(message, state, result.track)
                else:
                    await self.find_sources(
                        message, owner, result.track, callback.id
                    )
                return
            data = await state.get_data()
            if action == "l" and data.get("lyrics_session") == parts[2]:
                screen = lyrics_screen(
                    LyricsView.model_validate(data["lyrics"]),
                    parts[2],
                    int(parts[3]),
                )
                await message.edit_text(
                    screen.text,
                    parse_mode="HTML",
                    reply_markup=keyboard(screen),
                )
                return
            if action == "pick" and data.get("music_session") == parts[2]:
                values = MusicResults.model_validate(data["music_results"])
                index = int(parts[3])
                if not 0 <= index < len(values.tracks):
                    raise ValueError("expired_music_result")
                track = values.tracks[index]
                await state.update_data(selected_music=track.model_dump())
                screen = Screen(
                    track_text(track),
                    (
                        (
                            Button(
                                "📝 متن آهنگ", f"mu:selectedlyrics:{parts[2]}"
                            ),
                            Button(
                                "⬇️ نسخه‌های قابل دریافت",
                                f"mu:selectedsources:{parts[2]}",
                                "primary",
                            ),
                        ),
                    ),
                )
                await message.answer(
                    screen.text,
                    parse_mode="HTML",
                    reply_markup=keyboard(screen),
                )
                return
            if (
                action in {"selectedlyrics", "selectedsources"}
                and data.get("music_session") == parts[2]
            ):
                track = MusicTrack.model_validate(data["selected_music"])
                if action == "selectedlyrics":
                    await self.show_lyrics(message, state, track)
                else:
                    await self.find_sources(message, owner, track, callback.id)
                return
            await message.answer(
                "این نتیجه قدیمی شده؛ دوباره آهنگ را جست‌وجو کن."
            )
        except (
            DownloadRequestFailed,
            ValueError,
            KeyError,
            IndexError,
        ) as error:
            await answer_screen(message, error_screen(str(error)))
