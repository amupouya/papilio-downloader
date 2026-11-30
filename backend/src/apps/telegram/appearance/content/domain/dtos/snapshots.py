from papilio.schemas.inputs import BaseDTO


class TelegramContentSnapshot(BaseDTO):
    texts: dict[str, str]
    images: dict[str, str]
