from dishka import Provider, Scope, provide

from .app.commands.downloads import ConfirmedDownloadCommand
from .app.interfaces.commands import IConfirmedDownloads
from .app.interfaces.queries import IUserStats
from .app.queries.channels import ChannelStatsQuery
from .infra.pg.repositories.downloads import UserStatRepository


class UserStatProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(UserStatRepository)
    command = provide(ConfirmedDownloadCommand, provides=IConfirmedDownloads)
    query = provide(ChannelStatsQuery, provides=IUserStats)
