from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import KeyType
from pydantic import Field

from .images import TelegramImage

type BotText = Annotated[str, Field(min_length=1, max_length=4096)]
type BotTextKey = Annotated[
    str, Field(pattern=r"^[a-z][a-z0-9_]*$", max_length=35)
]


class TelegramContentWrite(BaseDTO):
    texts: dict[BotTextKey, BotText] = Field(
        default_factory=dict, max_length=320
    )
    images: dict[KeyType, TelegramImage] = Field(
        default_factory=dict, max_length=64
    )
