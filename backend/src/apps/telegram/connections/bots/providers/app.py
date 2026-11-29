from dishka import Provider, Scope, alias, provide

from src.apps.telegram.connections.bots.app.executions.registration import (
    BotRegistrationExecution,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramAccountGateway,
    ITelegramCredentials,
)
from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationExecution,
    IBotRegistrationPipeline,
)
from src.apps.telegram.connections.bots.app.pipelines.registration import (
    BotRegistrationPipeline,
)
from src.apps.telegram.connections.bots.app.services.credentials import (
    TelegramCredentials,
)
from src.apps.telegram.connections.bots.app.services.probe import (
    TelegramBotProbe,
)
from src.apps.telegram.connections.bots.infra.aiogram.accounts import (
    TelegramAccountGateway,
)


class TelegramBotAppProvider(Provider):
    scope = Scope.APP

    gateway = provide(TelegramAccountGateway, provides=ITelegramAccountGateway)
    credentials = provide(TelegramCredentials)
    credential_codec = alias(
        TelegramCredentials, provides=ITelegramCredentials
    )
    probe = provide(TelegramBotProbe)
    execution = provide(
        BotRegistrationExecution, provides=IBotRegistrationExecution
    )
    registrations = provide(
        BotRegistrationPipeline, provides=IBotRegistrationPipeline
    )
