from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart

from src.apps.telegram_ui.deliveries.infra.aiogram.saved import FileSaved
from src.apps.telegram_ui.interaction.tg.bindings import (
    DefaultFormatPick,
    DeliveryPick,
    DownloadFormatInspect,
    DownloadFormatPick,
    MenuAction,
    ProviderPick,
    ResultPick,
    SettingsPage,
    SettingsPick,
)
from src.apps.telegram_ui.interaction.tg.formats import (
    default_format_pick,
    format_inspect,
    format_pick,
    quality_command,
)
from src.apps.telegram_ui.interaction.tg.handlers import (
    delivery_pick,
    help_command,
    input_message,
    menu_action,
    provider_pick,
    result_pick,
    search_command,
    sources_command,
    start,
)
from src.apps.telegram_ui.interaction.tg.inline import inline_search
from src.apps.telegram_ui.interaction.tg.saved import remove_saved_document
from src.apps.telegram_ui.interaction.tg.settings import (
    settings_command,
    settings_page,
    settings_pick,
)


class DownloaderRouter(Router):
    def __init__(self) -> None:
        """Register native handlers for private downloader chats."""
        super().__init__(name="papilio.downloader")
        self.message.filter(F.chat.type == ChatType.PRIVATE)
        self.message.register(start, CommandStart())
        self.message.register(help_command, Command("help"))
        self.message.register(sources_command, Command("sources"))
        self.message.register(search_command, Command("search"))
        self.message.register(quality_command, Command("quality"))
        self.message.register(settings_command, Command("settings"))
        self.message.register(input_message, (F.text | F.caption))
        self.callback_query.register(menu_action, MenuAction.filter())
        self.callback_query.register(settings_page, SettingsPage.filter())
        self.callback_query.register(settings_pick, SettingsPick.filter())
        self.callback_query.register(provider_pick, ProviderPick.filter())
        self.callback_query.register(result_pick, ResultPick.filter())
        self.callback_query.register(format_pick, DownloadFormatPick.filter())
        self.callback_query.register(
            format_inspect, DownloadFormatInspect.filter()
        )
        self.callback_query.register(
            default_format_pick, DefaultFormatPick.filter()
        )
        self.callback_query.register(delivery_pick, DeliveryPick.filter())
        self.callback_query.register(remove_saved_document, FileSaved.filter())
        self.inline_query.register(inline_search)
