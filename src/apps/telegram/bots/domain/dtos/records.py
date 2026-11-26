from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, PageType, PerPageType
from pydantic import Field, Secret, StringConstraints

type BotToken = Secret[
    Annotated[
        str,
        StringConstraints(
            pattern=r"^[0-9]+:[A-Za-z0-9_-]+$",
        ),
    ]
]


class TelegramBotWrite(BaseDTO):
    token: BotToken = Field(repr=False)
    owner_telegram_id: IdType | None = None


class TelegramBotPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
