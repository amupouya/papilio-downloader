"""Bot-owned Telegram identity and command-menu configuration."""

import asyncio

from aiogram import Bot
from aiogram.types import (
    BotCommand,
    InputProfilePhotoStatic,
    MenuButtonCommands,
)

from downloader_bot.resources import artwork

NAME = "Papilio 🦋 | پاپیلیو"
SHORT_DESCRIPTION = "🦋 لینک بده، فایل بگیر • ویدیو MP4 و موسیقی MP3"
DESCRIPTION = (
    "🦋 به پاپیلیو خوش آمدی\n"
    "لینک بده، فایل بگیر ✨\n\n"
    "🎬 ویدیو MP4 • 🎧 موسیقی MP3\n"
    "📦 دریافت مجموعه‌ها در یک بسته\n"
    "📊 کارت پیشرفت، تاریخچه و سهمیه\n\n"
    "یک لینک عمومی بفرست تا شروع کنیم.\n"
    "هر فایل یا بسته تا ۲۰ مگابایت؛ دسترسی به محتوا به منبع بستگی دارد."
)
COMMANDS = [
    BotCommand(command="start", description="🦋 خانهٔ پاپیلیو"),
    BotCommand(command="jobs", description="📂 دانلودهای من"),
    BotCommand(command="usage", description="💎 سهمیهٔ من"),
    BotCommand(command="help", description="💡 راهنمای دانلود"),
    BotCommand(command="about", description="✨ دربارهٔ پاپیلیو"),
]


class BotBranding:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def configure(self) -> None:
        await asyncio.gather(
            self.bot.set_my_name(NAME),
            self.bot.set_my_description(DESCRIPTION),
            self.bot.set_my_description(DESCRIPTION, language_code="fa"),
            self.bot.set_my_short_description(SHORT_DESCRIPTION),
            self.bot.set_my_short_description(
                SHORT_DESCRIPTION, language_code="fa"
            ),
            self.bot.set_my_commands(COMMANDS),
            self.bot.set_my_commands(COMMANDS, language_code="fa"),
            self.bot.set_chat_menu_button(menu_button=MenuButtonCommands()),
        )

    async def profile_photo(self) -> None:
        # Upload only on operator invocation, rather than every restart.
        await self.bot.set_my_profile_photo(
            InputProfilePhotoStatic(photo=artwork("welcome"))
        )
