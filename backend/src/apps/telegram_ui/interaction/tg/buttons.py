from aiogram.types import InlineKeyboardButton, WebAppInfo

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)


class ButtonRenderer:
    @staticmethod
    def inline(
        appearance: BotAppearance,
        key: ButtonKey,
        label: str = "",
        *,
        callback_data: str | None = None,
        url: str | None = None,
        web_app: WebAppInfo | None = None,
        switch_inline_query_current_chat: str | None = None,
        variant: str | None = None,
    ) -> InlineKeyboardButton:
        """Render a saved appearance without changing the action."""
        saved = appearance.buttons.get(key)
        style = saved.style if saved is not None else None
        icon = saved.icon_custom_emoji_id if saved is not None else None
        emoji = saved.emoji if saved is not None else None
        caption = BotCopy.label(appearance, key, label or key.value)
        if key is ButtonKey.SEARCH_PICK and caption != label:
            caption = (
                caption.replace("{number}", label)
                if "{number}" in caption
                else f"{caption} {label}"
            )
        if variant is not None and caption != label:
            caption = (
                caption.replace("{quality}", variant)
                if "{quality}" in caption
                else f"{caption} · {variant}"
            )
        caption = caption[:96]
        if key is ButtonKey.PROMOTION_JOIN:
            caption = caption.replace("{channel}", label)
        text = f"{emoji} {caption}" if emoji and not icon else caption
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            url=url,
            web_app=web_app,
            switch_inline_query_current_chat=switch_inline_query_current_chat,
            style=style,
            icon_custom_emoji_id=icon,
        )
