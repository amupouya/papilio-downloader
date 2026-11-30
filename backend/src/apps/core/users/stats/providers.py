from dishka import Provider, Scope, provide

from .app.interfaces.reads import IUserStats
from .app.interfaces.writes import IConfirmedDownloads
from .app.services.channels import ChannelStatsReaderService
from .app.services.downloads import ConfirmedDownloadService
from .infra.pg.repositories.downloads import UserStatRepository


class UserStatProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserStatRepository)
    command = provide(ConfirmedDownloadService, provides=IConfirmedDownloads)
    query = provide(ChannelStatsReaderService, provides=IUserStats)
