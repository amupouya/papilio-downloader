from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, PageType, PerPageType
from pydantic import Field

from .types import BotToken


class TelegramBotWrite(BaseDTO):
    token: BotToken = Field(repr=False)
    owner_telegram_id: IdType | None = None


class TelegramBotPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
