from aiogram.types import InlineKeyboardMarkup, Message

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.audience.memberships.domain.models.access import (
    PromotionMembership,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.tg.bindings import MenuAction
from src.apps.telegram_ui.interaction.tg.buttons import ButtonRenderer
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo


class PromotionCard:
    @staticmethod
    async def show(
        message: Message,
        bot_id: int,
        result: PromotionMembership,
        photos: ITelegramPhoto,
        appearances: BotAppearance,
        *,
        shared: bool = False,
    ) -> None:
        """Show missing channels, their banners and a recheck action."""
        if not shared:
            if cover := appearances.images.get("membership"):
                await send_bot_photo(message, bot_id, cover, photos)
            for channel in result.missing:
                if channel.banner_url:
                    await send_bot_photo(
                        message,
                        bot_id,
                        channel.banner_url,
                        photos,
                        caption=channel.title,
                        timeout=3,
                    )

        buttons = [
            [
                ButtonRenderer.inline(
                    appearances,
                    ButtonKey.PROMOTION_JOIN,
                    channel.title[:60],
                    url=f"https://t.me/{channel.username}",
                )
            ]
            for channel in result.missing
        ]
        if not shared:
            buttons.append(
                [
                    ButtonRenderer.inline(
                        appearances,
                        ButtonKey.MEMBERSHIP_RECHECK,
                        callback_data=MenuAction(action="membership").pack(),
                    )
                ]
            )
        lines = (
            [BotCopy.text(appearances, CopyKey.MEMBERSHIP_REQUIRED)[:1800]]
            if result.missing
            else []
        )
        if result.unavailable:
            lines.append(
                BotCopy.text(appearances, CopyKey.MEMBERSHIP_UNAVAILABLE)[
                    :1800
                ]
            )
        respond = message.reply if shared else message.answer
        await respond(
            "\n\n".join(lines),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            if buttons
            else None,
        )
