from papilio.schemas.inputs import BaseDTO
from pydantic import Field

from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey


class TelegramContentDefaults(BaseDTO):
    texts: dict[str, str] = Field(default_factory=dict)
    buttons: dict[ButtonKey, TelegramButtonWrite] = Field(default_factory=dict)


class TelegramContentSnapshot(TelegramContentDefaults):
    images: dict[str, str]
