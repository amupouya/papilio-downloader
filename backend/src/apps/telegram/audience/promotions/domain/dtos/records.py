from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import PageType, PerPageType
from pydantic import StringConstraints
from pydantic_core import MISSING

from src.apps.telegram.appearance.content.domain.dtos.images import (
    TelegramImage,
)

type ChannelUsername = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, pattern=r"^@?[A-Za-z][A-Za-z0-9_]{0,31}$"
    ),
]


class PromotionPatch(BaseDTO):
    banner_url: TelegramImage | None | MISSING = MISSING
    active: bool | MISSING = MISSING


class PromotionWrite(PromotionPatch):
    username: ChannelUsername


class PromotionPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
