from dishka import Provider, Scope, provide

from .app.interfaces import IChatInstallationRecords, IChatInstallations
from .app.services import ChatInstallations
from .infra.pg.repositories.installations import ChatInstallationRepository


class TelegramChatInstallationProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        ChatInstallationRepository, provides=IChatInstallationRecords
    )
    connections = provide(ChatInstallations, provides=IChatInstallations)
