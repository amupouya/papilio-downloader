from dishka import Provider, Scope, provide

from src.apps.core.downloader.stats.app.interfaces.repositories import (
    IDownloadStatRepository,
)

from .app.interfaces.reads import IDownloadStats
from .app.interfaces.records import IDownloadStatsRecorder
from .app.interfaces.sources import IDownloadSourceStats
from .app.services.records import DownloadStatsRecorder
from .app.services.series import DownloadStatsReaderService
from .app.services.sources import DownloadSourceStatsReaderService
from .infra.pg.repositories.records import DownloadStatRepository


class DownloadStatsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(DownloadStatRepository, provides=IDownloadStatRepository)
    recorder = provide(DownloadStatsRecorder, provides=IDownloadStatsRecorder)
    queries = provide(DownloadStatsReaderService, provides=IDownloadStats)
    sources = provide(
        DownloadSourceStatsReaderService, provides=IDownloadSourceStats
    )
