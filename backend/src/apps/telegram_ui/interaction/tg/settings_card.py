from html import escape

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.settings.domain.enums.mode import DownloadMode
from src.apps.core.users.settings.domain.models.db import UserSettingsModel
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.shared.enums.locales import TelegramLocale

from .bindings import SettingsField, SettingsPage, SettingsPick
from .buttons import ButtonRenderer
from .presentation import Menu


class SettingsCard:
    fields: dict[SettingsField, ButtonKey] = {
        "language": ButtonKey.SETTINGS_LANGUAGE,
        "mode": ButtonKey.SETTINGS_MODE,
        "video_format": ButtonKey.SETTINGS_VIDEO,
        "audio_format": ButtonKey.SETTINGS_AUDIO,
    }

    @staticmethod
    def label(
        appearance: BotAppearance, field: SettingsField, value: str
    ) -> str:
        """Resolve a seeded label or format a technical quality value."""
        match field:
            case "language" | "mode":
                label = appearance.texts.get(
                    f"settings_{field}_{value}", value
                )
            case "video_format":
                label = f"{OutputFormat(value).height}p"
            case _:
                output = OutputFormat(value)
                label = (
                    BotCopy.label(
                        appearance, ButtonKey.DOWNLOAD_FORMAT_AUDIO, "Audio"
                    )
                    if output is OutputFormat.AUDIO
                    else f"MP3 · {output.bitrate} kbps"
                )
        return label

    @staticmethod
    def value(settings: UserSettingsModel, field: SettingsField) -> str:
        match field:
            case "language":
                value = (
                    settings.language.value if settings.language else "auto"
                )
            case "mode":
                value = settings.mode.value
            case "video_format":
                value = settings.video_format.value
            case _:
                value = settings.audio_format.value
        return value

    @classmethod
    def overview(
        cls, appearance: BotAppearance, settings: UserSettingsModel
    ) -> tuple[str, InlineKeyboardMarkup]:
        """Show saved settings and the four available controls."""
        title = escape(
            BotCopy.label(
                appearance, ButtonKey.SETTINGS, ButtonKey.SETTINGS.value
            )
        )
        labels = {
            field: cls.label(appearance, field, cls.value(settings, field))
            for field in cls.fields
        }
        summary = BotCopy.text(
            appearance,
            CopyKey.SETTINGS_SUMMARY,
            variables={
                "language": labels["language"],
                "mode": labels["mode"],
                "video": labels["video_format"],
                "audio": labels["audio_format"],
            },
        )
        rows = [
            [
                ButtonRenderer.inline(
                    appearance,
                    button,
                    callback_data=SettingsPage(field=field).pack(),
                )
            ]
            for field, button in cls.fields.items()
        ]
        rows.extend(Menu.back(appearance).inline_keyboard)
        return f"<b>{title}</b>\n\n{escape(summary)}", InlineKeyboardMarkup(
            inline_keyboard=rows
        )

    @classmethod
    def page(
        cls,
        appearance: BotAppearance,
        settings: UserSettingsModel,
        field: SettingsField,
    ) -> tuple[str, InlineKeyboardMarkup]:
        """Show a setting's choices and mark the current value."""
        match field:
            case "language":
                values = (
                    "auto",
                    *(language.value for language in TelegramLocale),
                )
            case "mode":
                values = tuple(mode.value for mode in DownloadMode)
            case "video_format":
                values = tuple(option.value for option in OutputFormat.video())
            case _:
                values = (
                    OutputFormat.AUDIO.value,
                    *(option.value for option in OutputFormat.mp3()),
                )

        current = cls.value(settings, field)
        rows = []
        for value in values:
            caption = cls.label(appearance, field, value)
            selected = value == current
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"✓ {caption}" if selected else caption,
                        style=ButtonStyle.SUCCESS if selected else None,
                        callback_data=SettingsPick(
                            field=field, value=value
                        ).pack(),
                    )
                ]
            )
        rows.append(
            [
                ButtonRenderer.inline(
                    appearance,
                    ButtonKey.SETTINGS,
                    callback_data=SettingsPage(field="overview").pack(),
                )
            ]
        )
        button = cls.fields[field]
        return (
            f"<b>{escape(BotCopy.label(appearance, button, field))}</b>",
            InlineKeyboardMarkup(inline_keyboard=rows),
        )
