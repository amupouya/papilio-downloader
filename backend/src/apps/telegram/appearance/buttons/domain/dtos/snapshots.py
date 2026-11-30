from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.appearance.buttons.domain.models.db import (
    TelegramButtonModel,
)


class TelegramButtonSettings(BaseDTO):
    items: list[TelegramButtonModel]
