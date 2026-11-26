from dishka import Provider, Scope, provide

from src.apps.telegram.emoji.app.interfaces.sets import (
    ITelegramEmoji,
    ITelegramEmojiGateway,
)
from src.apps.telegram.emoji.app.services.sets import TelegramEmoji
from src.apps.telegram.emoji.infra.aiogram.sets import TelegramEmojiGateway


class TelegramEmojiProvider(Provider):
    scope = Scope.REQUEST

    gateway = provide(
        TelegramEmojiGateway, provides=ITelegramEmojiGateway, scope=Scope.APP
    )
    emoji = provide(TelegramEmoji, provides=ITelegramEmoji)
