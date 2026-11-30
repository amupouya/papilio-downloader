from papilio.schemas.inputs import BaseDTO

from ..models.records import TelegramButtonModel


class TelegramButtonSettings(BaseDTO):
    items: list[TelegramButtonModel]
