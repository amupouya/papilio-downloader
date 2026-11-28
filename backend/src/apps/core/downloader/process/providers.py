from dishka import Provider, Scope, provide

from src.apps.core.downloader.process.app.interfaces.access import (
    IProcessAccess,
)
from src.apps.core.downloader.process.app.interfaces.progress import (
    ILiveProgress,
    IProcessObserver,
    IProcessSamples,
)
from src.apps.core.downloader.process.app.interfaces.queries import (
    IProcessQueries,
)
from src.apps.core.downloader.process.app.queries.progress import (
    ProcessQueries,
)
from src.apps.core.downloader.process.app.queries.samples import LiveProgress
from src.apps.core.downloader.process.app.services.access import ProcessAccess
from src.apps.core.downloader.process.app.services.progress import (
    ProcessObserver,
)
from src.apps.core.downloader.process.infra.redis.repositories.samples import (
    ProcessSamples,
)


class DownloadProcessProvider(Provider):
    scope = Scope.APP

    samples = provide(ProcessSamples, provides=IProcessSamples)
    observer = provide(ProcessObserver, provides=IProcessObserver)
    live = provide(LiveProgress, provides=ILiveProgress)
    access = provide(
        ProcessAccess, provides=IProcessAccess, scope=Scope.REQUEST
    )
    queries = provide(
        ProcessQueries, provides=IProcessQueries, scope=Scope.REQUEST
    )
