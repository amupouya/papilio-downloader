from aiogram.types import InlineKeyboardButton, WebAppInfo

from src.apps.telegram.buttons.domain.enums.keys import (
    ButtonCatalog,
    ButtonKey,
)
from src.apps.telegram.buttons.domain.results.appearance import (
    ButtonAppearances,
)


class ButtonRenderer:
    @staticmethod
    def inline(
        appearances: ButtonAppearances,
        key: ButtonKey,
        label: str,
        *,
        callback_data: str | None = None,
        url: str | None = None,
        web_app: WebAppInfo | None = None,
    ) -> InlineKeyboardButton:
        """Render a saved appearance without changing the action."""
        default = ButtonCatalog.by_key[key]
        saved = appearances.get(key)
        style = saved.style if saved is not None else default.default_style
        icon = saved.icon_custom_emoji_id if saved is not None else None
        emoji = saved.emoji if saved is not None else None
        text = label if icon else f"{emoji or default.default_emoji} {label}"
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            url=url,
            web_app=web_app,
            style=style,
            icon_custom_emoji_id=icon,
        )
