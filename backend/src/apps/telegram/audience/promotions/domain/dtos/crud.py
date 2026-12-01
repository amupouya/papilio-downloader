from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import PageType, PerPageType
from pydantic_core import MISSING

from src.apps.telegram.appearance.content.domain.dtos.types import (
    TelegramImage,
)

from .types import ChannelUsername


class PromotionPatch(BaseDTO):
    banner_url: TelegramImage | None | MISSING = MISSING
    active: bool | MISSING = MISSING


class PromotionWrite(PromotionPatch):
    username: ChannelUsername


class PromotionPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
