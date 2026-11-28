from dishka import Provider, Scope, provide

from .app.interfaces.queries import IDownloadStats
from .app.interfaces.records import IDownloadStatsRecorder
from .app.interfaces.sources import IDownloadSourceStats
from .app.queries.series import DownloadStatsQuery
from .app.queries.sources import DownloadSourceStatsQuery
from .app.services.records import DownloadStatsRecorder
from .infra.pg.repositories.records import DownloadStatRepository


class DownloadStatsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(DownloadStatRepository)
    recorder = provide(DownloadStatsRecorder, provides=IDownloadStatsRecorder)
    queries = provide(DownloadStatsQuery, provides=IDownloadStats)
    sources = provide(DownloadSourceStatsQuery, provides=IDownloadSourceStats)
