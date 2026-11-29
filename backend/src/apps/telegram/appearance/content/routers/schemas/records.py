from papilio.schemas.outputs import BaseOutput


class TelegramContentOutput(BaseOutput):
    texts: dict[str, str]
    images: dict[str, str]


class TelegramImageOutput(BaseOutput):
    path: str
