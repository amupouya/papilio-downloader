from dishka import Provider, Scope, provide

from src.apps.telegram.appearance.emoji.app.executions.changes import (
    EmojiChangeExecution,
)
from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeExecution,
    IEmojiChangePipeline,
    IEmojiChangeRepository,
    IEmojiChangeService,
)
from src.apps.telegram.appearance.emoji.app.interfaces.sets import (
    ITelegramEmoji,
    ITelegramEmojiGateway,
)
from src.apps.telegram.appearance.emoji.app.pipelines.changes import (
    EmojiChangePipeline,
)
from src.apps.telegram.appearance.emoji.app.services.changes import (
    EmojiChanges,
)
from src.apps.telegram.appearance.emoji.app.services.edit_changes import (
    EmojiChangeService,
)
from src.apps.telegram.appearance.emoji.app.services.sets import TelegramEmoji
from src.apps.telegram.appearance.emoji.infra.aiogram.sets import (
    TelegramEmojiGateway,
)
from src.apps.telegram.appearance.emoji.infra.pg.repositories.changes import (
    EmojiChangeRepository,
)


class TelegramEmojiAppProvider(Provider):
    scope = Scope.APP

    gateway = provide(TelegramEmojiGateway, provides=ITelegramEmojiGateway)
    execution = provide(EmojiChangeExecution, provides=IEmojiChangeExecution)
    pipeline = provide(EmojiChangePipeline, provides=IEmojiChangePipeline)


class TelegramEmojiRequestProvider(Provider):
    scope = Scope.REQUEST

    emoji = provide(TelegramEmoji, provides=ITelegramEmoji)
    repository = provide(
        EmojiChangeRepository, provides=IEmojiChangeRepository
    )
    changes = provide(EmojiChanges)
    command = provide(EmojiChangeService, provides=IEmojiChangeService)
