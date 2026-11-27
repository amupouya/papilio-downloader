from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram.memberships.domain.results.access import (
    PromotionMembership,
)
from src.apps.telegram_ui.interaction.tg.bindings import MenuAction
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo


class PromotionCard:
    @staticmethod
    async def show(
        message: Message,
        bot_id: int,
        result: PromotionMembership,
        downloads: IFileDownload,
    ) -> None:
        """Show missing channels, their banners and a recheck action."""
        for channel in result.missing:
            if channel.banner_url:
                await send_bot_photo(
                    message,
                    bot_id,
                    channel.banner_url,
                    downloads,
                    caption=channel.title,
                    timeout=3,
                )

        buttons = [
            [
                InlineKeyboardButton(
                    text=f"↗ {channel.title}"[:60],
                    url=f"https://t.me/{channel.username}",
                )
            ]
            for channel in result.missing
        ]
        buttons.append(
            [
                InlineKeyboardButton(
                    text="✓ بررسی دوبارهٔ عضویت",
                    callback_data=MenuAction(action="membership").pack(),
                )
            ]
        )
        lines = (
            [
                "📣 برای دانلود، عضو کانال‌های زیر شو "
                "و عضویتت را دوباره بررسی کن."
            ]
            if result.missing
            else []
        )
        if result.unavailable:
            lines.append(
                "فعلاً نتوانستم عضویت را از تلگرام تأیید کنم. "
                "کمی بعد دوباره امتحان کن."
            )
        await message.answer(
            "\n\n".join(lines),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        )
