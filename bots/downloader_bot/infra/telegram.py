import base64
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import (
    BufferedInputFile,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from downloader_bot.domain.screens import Screen
from downloader_contracts.api import DeliveryResult
from downloader_contracts.media import MediaMetadata


class TelegramClient:
    def __init__(self, bot: Bot, upload_seconds: int = 110):
        self.bot = bot
        self.upload_seconds = upload_seconds

    async def edit(self, owner: int, message_id: int, screen: Screen) -> bool:
        try:
            await self.bot.edit_message_text(
                screen.text,
                chat_id=owner,
                message_id=message_id,
                parse_mode="HTML",
                reply_markup=keyboard(screen),
                request_timeout=5,
            )
        except TelegramBadRequest as error:
            return "message is not modified" in str(error).lower()
        except Exception:
            return False
        return True

    async def send_file(
        self,
        owner: int,
        path: Path | None,
        filename: str,
        caption: str,
        *,
        file_id: str | None = None,
        media: MediaMetadata | None = None,
        details_action: str | None = None,
    ) -> DeliveryResult:
        try:
            artwork = (
                BufferedInputFile(
                    base64.b64decode(media.cover_jpeg), filename="cover.jpg"
                )
                if file_id is None and media is not None and media.cover_jpeg
                else None
            )
            markup = (
                InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="📋 کپشن و اطلاعات کامل",
                                callback_data=details_action,
                                style="success"
                                if filename.lower().endswith(".mp3")
                                else "primary",
                            )
                        ]
                    ]
                )
                if details_action
                else None
            )
            if markup is not None and details_action is not None:
                parts = details_action.split(":")
                if (
                    len(parts) == 4
                    and parts[2] == "-1"
                    and filename.lower().endswith((".mp3", ".mp4"))
                ):
                    markup.inline_keyboard.append(
                        [
                            InlineKeyboardButton(
                                text="＋ افزودن به پلی‌لیست",
                                callback_data=f"lib:add:{parts[1]}",
                            )
                        ]
                    )
            if file_id is None and path is None:
                return DeliveryResult(outcome="rejected")
            if file_id is not None:
                upload = file_id
            else:
                assert path is not None
                upload = FSInputFile(path, filename=filename)
            if filename.lower().endswith(".mp3"):
                message = await self.bot.send_audio(
                    owner,
                    upload,
                    performer=audio_performer(media),
                    title=audio_title(media),
                    thumbnail=artwork,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=markup,
                    request_timeout=self.upload_seconds,
                )
            elif filename.lower().endswith(".mp4"):
                message = await self.bot.send_video(
                    owner,
                    upload,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=markup,
                    supports_streaming=True,
                    cover=artwork,
                    request_timeout=self.upload_seconds,
                )
            else:
                message = await self.bot.send_document(
                    owner,
                    upload,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=markup,
                    request_timeout=self.upload_seconds,
                )
            uploaded = (
                getattr(message, "audio", None)
                or getattr(message, "video", None)
                or getattr(message, "document", None)
            )
            identity = getattr(self.bot, "id", None)
            reference = getattr(uploaded, "file_id", None)
            return DeliveryResult(
                outcome="sent",
                message_id=message.message_id,
                telegram_file_id=reference
                if isinstance(reference, str)
                else None,
                bot_id=identity if isinstance(identity, int) else None,
            )
        except TelegramBadRequest as error:
            invalid_reference = file_id is not None and any(
                text in str(error).lower()
                for text in (
                    "wrong file identifier",
                    "wrong remote file identifier",
                    "file reference expired",
                    "file_id is invalid",
                )
            )
            return DeliveryResult(
                outcome="cache_miss" if invalid_reference else "rejected"
            )
        except (
            TelegramForbiddenError,
            TelegramRetryAfter,
            FileNotFoundError,
        ):
            return DeliveryResult(outcome="rejected")
        except Exception:
            return DeliveryResult(outcome="unknown")

    async def notify(self, owner: int, text: str) -> bool:
        try:
            await self.bot.send_message(owner, text, request_timeout=10)
        except Exception:
            return False
        return True


def audio_performer(media: MediaMetadata | None) -> str | None:
    if media is None:
        return None
    for key in ("artist", "artists"):
        value = media.facts.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:64]
    if media.provider in {"soundcloud", "spotify"} and media.author:
        return media.author.strip()[:64] or None
    return None


def audio_title(media: MediaMetadata | None) -> str | None:
    if media is None:
        return None
    value = media.facts.get("track")
    if isinstance(value, str) and value.strip():
        return value.strip()[:64]
    return media.title.strip()[:64] if media.title else None


def keyboard(screen: Screen) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=button.text,
                    callback_data=button.action
                    if button.url is None
                    else None,
                    url=button.url,
                    style=button.style,
                )
                for button in row
            ]
            for row in screen.buttons
        ]
    )
