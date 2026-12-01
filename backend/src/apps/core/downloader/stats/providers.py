from dishka import Provider, Scope, provide

from src.apps.core.downloader.stats.app.interfaces.repositories import (
    IDownloadStatRepository,
)

from .app.interfaces.reads import IDownloadStats
from .app.interfaces.recording import IDownloadStatsRecorder
from .app.interfaces.sources import IDownloadSourceStats
from .app.services.recording import DownloadStatsRecorder
from .app.services.series import DownloadStatsReaderService
from .app.services.sources import DownloadSourceStatsReaderService
from .infra.pg.repositories.stats import DownloadStatRepository


class DownloadStatsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(DownloadStatRepository, provides=IDownloadStatRepository)
    recorder = provide(DownloadStatsRecorder, provides=IDownloadStatsRecorder)
    queries = provide(DownloadStatsReaderService, provides=IDownloadStats)
    sources = provide(
        DownloadSourceStatsReaderService, provides=IDownloadSourceStats
    )
