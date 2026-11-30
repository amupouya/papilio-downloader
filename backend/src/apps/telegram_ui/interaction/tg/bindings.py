from typing import Literal

from aiogram.filters.callback_data import CallbackData

from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.telegram_ui.interaction.domain.enums.search import SearchSource


class MenuAction(CallbackData, prefix="pad"):
    action: Literal["home", "search", "sources", "help", "membership"]


type SettingsField = Literal[
    "language", "mode", "video_format", "audio_format"
]


class SettingsPage(CallbackData, prefix="padsp"):
    field: SettingsField | Literal["overview"]


class SettingsPick(CallbackData, prefix="padsc"):
    field: SettingsField
    value: str


class ProviderPick(CallbackData, prefix="padp"):
    source: SearchSource


class ResultPick(CallbackData, prefix="padr"):
    index: int


class DeliveryPick(CallbackData, prefix="padd"):
    id: int


class DownloadFormatPick(CallbackData, prefix="padf"):
    request_id: int
    output_format: OutputFormat | None = None


class DownloadFormatInspect(CallbackData, prefix="padfi"):
    request_id: int


class DefaultFormatPick(CallbackData, prefix="padq"):
    output_format: OutputFormat
