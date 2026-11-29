from dishka import Provider, Scope, provide

from src.apps.telegram.connections.bots.app.commands.registration import (
    BotRegistrationCommand,
)
from src.apps.telegram.connections.bots.app.commands.verification import (
    BotRegistrationCompletion,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBotHealth,
    ITelegramBotRecords,
    ITelegramBots,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationCommand,
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.app.pipelines.health import (
    TelegramBotHealth,
)
from src.apps.telegram.connections.bots.app.services.health import (
    TelegramHealthRecords,
)
from src.apps.telegram.connections.bots.app.services.records import (
    TelegramBots,
)
from src.apps.telegram.connections.bots.app.services.registrations import (
    BotRegistrations,
)
from src.apps.telegram.connections.bots.infra.pg.repositories.records import (
    TelegramBotRepository,
)

from ..infra.pg.repositories.registrations import (
    BotRegistrationRepository,
)


class TelegramBotRequestProvider(Provider):
    scope = Scope.REQUEST

    health_records = provide(TelegramHealthRecords)
    health = provide(TelegramBotHealth, provides=ITelegramBotHealth)
    records = provide(TelegramBotRepository, provides=ITelegramBotRecords)
    bots = provide(TelegramBots, provides=ITelegramBots)
    attempts = provide(
        BotRegistrationRepository, provides=IBotRegistrationRecords
    )
    registrations = provide(BotRegistrations)
    completion = provide(BotRegistrationCompletion)
    admission = provide(
        BotRegistrationCommand, provides=IBotRegistrationCommand
    )
