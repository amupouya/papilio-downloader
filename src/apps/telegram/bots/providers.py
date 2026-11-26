from dishka import Provider, Scope, provide

from src.apps.telegram.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
    ITelegramBotHealth,
    ITelegramBotRecords,
    ITelegramBots,
)
from src.apps.telegram.bots.app.pipelines.health import TelegramBotHealth
from src.apps.telegram.bots.app.services.credentials import TelegramCredentials
from src.apps.telegram.bots.app.services.health import TelegramHealthRecords
from src.apps.telegram.bots.app.services.probe import TelegramBotProbe
from src.apps.telegram.bots.app.services.records import TelegramBots
from src.apps.telegram.bots.infra.aiogram.accounts import (
    TelegramAccountGateway,
)
from src.apps.telegram.bots.infra.pg.repositories.records import (
    TelegramBotRepository,
)


class TelegramBotProvider(Provider):
    scope = Scope.REQUEST

    gateway = provide(
        TelegramAccountGateway,
        provides=ITelegramAccountGateway,
        scope=Scope.APP,
    )
    credentials = provide(TelegramCredentials, scope=Scope.APP)
    health_records = provide(TelegramHealthRecords)
    probe = provide(TelegramBotProbe, scope=Scope.APP)
    health = provide(TelegramBotHealth, provides=ITelegramBotHealth)
    records = provide(TelegramBotRepository, provides=ITelegramBotRecords)
    bots = provide(TelegramBots, provides=ITelegramBots)
