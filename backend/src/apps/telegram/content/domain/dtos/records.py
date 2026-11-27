from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import KeyType
from pydantic import Field

from .images import TelegramImage

type BotText = Annotated[str, Field(min_length=1, max_length=4096)]


class TelegramContentWrite(BaseDTO):
    texts: dict[KeyType, BotText] = Field(default_factory=dict, max_length=64)
    images: dict[KeyType, TelegramImage] = Field(
        default_factory=dict, max_length=64
    )
