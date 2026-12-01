from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import KeyType
from pydantic import Field

from src.apps.telegram.appearance.content.domain.dtos.types import (
    TelegramImage,
)

from .types import BotText, BotTextKey


class TelegramContentWrite(BaseDTO):
    texts: dict[BotTextKey, BotText] = Field(
        default_factory=dict, max_length=384
    )
    images: dict[KeyType, TelegramImage] = Field(
        default_factory=dict, max_length=64
    )
