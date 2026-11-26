from dishka import Provider, Scope, provide

from src.apps.telegram.content.app.interfaces.records import (
    ITelegramContent,
    ITelegramContentRecords,
)
from src.apps.telegram.content.app.services.records import TelegramContent
from src.apps.telegram.content.infra.pg.repositories.records import (
    TelegramContentRepository,
)


class TelegramContentProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramContentRepository, provides=ITelegramContentRecords
    )
    content = provide(TelegramContent, provides=ITelegramContent)
