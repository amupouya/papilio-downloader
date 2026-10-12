from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import (
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from downloader_bot.domain.screens import Screen
from downloader_contracts.api import DeliveryResult


class TelegramClient:
    def __init__(self, bot: Bot):
        self.bot = bot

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
        self, owner: int, path: Path, filename: str, caption: str
    ) -> DeliveryResult:
        try:
            media = FSInputFile(path, filename=filename)
            if filename.lower().endswith(".mp3"):
                message = await self.bot.send_audio(
                    owner, media, caption=caption, request_timeout=110
                )
            elif filename.lower().endswith(".mp4"):
                message = await self.bot.send_video(
                    owner,
                    media,
                    caption=caption,
                    supports_streaming=True,
                    request_timeout=110,
                )
            else:
                message = await self.bot.send_document(
                    owner,
                    media,
                    caption=caption,
                    request_timeout=110,
                )
            return DeliveryResult(
                outcome="sent", message_id=message.message_id
            )
        except (
            TelegramBadRequest,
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


def keyboard(screen: Screen) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=button.text,
                    callback_data=button.action,
                    style=button.style,
                )
                for button in row
            ]
            for row in screen.buttons
        ]
    )
