"""Dismiss old discovery actions without admitting downloads or searches."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from downloader_bot.infra.screens import answer_screen
from downloader_bot.presentation import home_screen


class RetiredMusicUpdates:
    def __init__(self):
        self.router = Router(name="retired-music-discovery")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(
            self.home, Command("music", "lyrics", "recognize")
        )
        self.router.callback_query.register(
            self.removed, F.data.startswith("mu:")
        )

    async def home(self, message: Message):
        await answer_screen(message, home_screen())

    async def removed(self, callback: CallbackQuery):
        await callback.answer("این بخش از بات حذف شده است.", show_alert=True)
