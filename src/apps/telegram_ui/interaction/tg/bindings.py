from typing import Literal

from aiogram.filters.callback_data import CallbackData

from src.apps.telegram_ui.interaction.domain.search import SearchSource


class MenuAction(CallbackData, prefix="pad"):
    action: Literal["home", "search", "help", "membership"]


class ProviderPick(CallbackData, prefix="padp"):
    source: SearchSource


class ResultPick(CallbackData, prefix="padr"):
    index: int


class DeliveryPick(CallbackData, prefix="padd"):
    id: int
