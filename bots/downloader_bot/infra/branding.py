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
SHORT_DESCRIPTION = "🦋 موسیقی، ویدیو و پلی‌لیست‌های تو • پاپیلیو"
DESCRIPTION = (
    "🦋 پاپیلیو | موسیقی و ویدیوهای تو\n"
    "لینک را بفرست، فایل را همین‌جا بگیر.\n\n"
    "🎧 موسیقی MP3 · 🎬 ویدیو MP4\n"
    "🔗 YouTube، Instagram، SoundCloud، Spotify و بیشتر\n"
    "🎶 پلی‌لیست بساز، ترتیبش را بچین و همه را یک‌جا بگیر\n"
    "📊 درصد دانلود زنده، سهمیه و گزارش شخصی\n\n"
    "فایل‌ها جدا و به‌ترتیب ارسال می‌شوند.\n"
    "برای شروع، یک لینک عمومی بفرست ✨"
)
COMMANDS = [
    BotCommand(command="start", description="🦋 خانهٔ پاپیلیو"),
    BotCommand(command="music", description="🎧 پیدا کردن آهنگ و متن"),
    BotCommand(
        command="recognize", description="🎧 شناسایی آهنگ از لینک یا فایل"
    ),
    BotCommand(command="lyrics", description="📝 جست‌وجوی متن آهنگ"),
    BotCommand(command="playlists", description="🎶 پلی‌لیست‌های من"),
    BotCommand(command="library", description="📚 کتابخانهٔ من"),
    BotCommand(command="settings", description="⚙️ تنظیمات دانلود"),
    BotCommand(command="jobs", description="📂 دانلودهای من"),
    BotCommand(command="stats", description="📊 گزارش منابع دانلود"),
    BotCommand(command="usage", description="💎 سهمیهٔ من"),
    BotCommand(command="help", description="💡 راهنمای دانلود"),
    BotCommand(command="support", description="⭐ حمایت داوطلبانه"),
    BotCommand(command="terms", description="📜 شرایط حمایت"),
    BotCommand(command="paysupport", description="💬 پشتیبانی پرداخت"),
    BotCommand(command="about", description="✨ دربارهٔ پاپیلیو"),
]


class BotBranding:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def configure(self) -> None:
        (
            name,
            description,
            fa_description,
            short,
            fa_short,
        ) = await asyncio.gather(
            self.bot.get_my_name(),
            self.bot.get_my_description(),
            self.bot.get_my_description(language_code="fa"),
            self.bot.get_my_short_description(),
            self.bot.get_my_short_description(language_code="fa"),
        )
        commands, fa_commands, menu = await asyncio.gather(
            self.bot.get_my_commands(),
            self.bot.get_my_commands(language_code="fa"),
            self.bot.get_chat_menu_button(),
        )
        changes = []
        if name.name != NAME:
            changes.append(self.bot.set_my_name(NAME))
        if description.description != DESCRIPTION:
            changes.append(self.bot.set_my_description(DESCRIPTION))
        if fa_description.description != DESCRIPTION:
            changes.append(
                self.bot.set_my_description(DESCRIPTION, language_code="fa")
            )
        if short.short_description != SHORT_DESCRIPTION:
            changes.append(
                self.bot.set_my_short_description(SHORT_DESCRIPTION)
            )
        if fa_short.short_description != SHORT_DESCRIPTION:
            changes.append(
                self.bot.set_my_short_description(
                    SHORT_DESCRIPTION, language_code="fa"
                )
            )
        expected_menu = [(c.command, c.description) for c in COMMANDS]
        if [(c.command, c.description) for c in commands] != expected_menu:
            changes.append(self.bot.set_my_commands(COMMANDS))
        if [(c.command, c.description) for c in fa_commands] != expected_menu:
            changes.append(
                self.bot.set_my_commands(COMMANDS, language_code="fa")
            )
        if not isinstance(menu, MenuButtonCommands):
            changes.append(
                self.bot.set_chat_menu_button(menu_button=MenuButtonCommands())
            )
        if changes:
            await asyncio.gather(*changes)

    async def profile_photo(self) -> None:
        # Upload only on operator invocation, rather than every restart.
        await self.bot.set_my_profile_photo(
            InputProfilePhotoStatic(photo=artwork("welcome"))
        )
