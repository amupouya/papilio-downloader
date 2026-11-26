from typing import Annotated, Literal

from aiogram.enums import ButtonStyle
from papilio.schemas.inputs import BaseDTO
from pydantic import Field

type KeyboardStyle = Literal[
    ButtonStyle.PRIMARY, ButtonStyle.SUCCESS, ButtonStyle.DANGER
]


class TelegramButtonWrite(BaseDTO):
    style: KeyboardStyle | None = None
    emoji: Annotated[str, Field(min_length=1, max_length=16)] | None = None
    custom_emoji_id: Annotated[str, Field(pattern=r"^[0-9]{1,20}$")] | None = (
        None
    )
