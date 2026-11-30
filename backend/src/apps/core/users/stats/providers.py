from dishka import Provider, Scope, provide

from src.apps.core.users.stats.app.interfaces.repositories import (
    IUserStatRepository,
)

from .app.interfaces.reads import IUserStats
from .app.interfaces.writes import IConfirmedDownloads
from .app.services.channels import ChannelStatsReaderService
from .app.services.downloads import ConfirmedDownloadService
from .infra.pg.repositories.downloads import UserStatRepository


class UserStatProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserStatRepository, provides=IUserStatRepository)
    command = provide(ConfirmedDownloadService, provides=IConfirmedDownloads)
    query = provide(ChannelStatsReaderService, provides=IUserStats)
