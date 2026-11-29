from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from src.apps.telegram.appearance.buttons.domain.enums.keys import (
    ButtonCatalog,
    ButtonKey,
)
from src.apps.telegram_ui.deliveries.domain.results.notices import (
    SavedFileAction,
)


class FileSaved(CallbackData, prefix="padsaved"):
    pass


class SavedFileKeyboard:
    @staticmethod
    def build(action: SavedFileAction) -> InlineKeyboardMarkup:
        """Build the confirmation action for the document being sent.

        Args:
            action: The saved label and effective Telegram button appearance.
        Returns:
            One button attached to the document itself.
        """
        spec = ButtonCatalog.by_key[ButtonKey.FILE_SAVED]
        icon = action.appearance.icon_custom_emoji_id
        emoji = action.appearance.emoji or spec.default_emoji
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=action.label
                        if icon
                        else f"{emoji} {action.label}",
                        callback_data=FileSaved().pack(),
                        style=action.appearance.style,
                        icon_custom_emoji_id=icon,
                    )
                ]
            ]
        )
