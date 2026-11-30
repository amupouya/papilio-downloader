from dishka import Provider, Scope, provide

from src.apps.core.downloader.process.app.interfaces.access import (
    IProcessAccess,
)
from src.apps.core.downloader.process.app.interfaces.progress import (
    ILiveProgress,
    IProcessObserver,
    IProcessSamples,
)
from src.apps.core.downloader.process.app.interfaces.progress_reader import (
    IProgressReaderService,
)
from src.apps.core.downloader.process.app.services.access import ProcessAccess
from src.apps.core.downloader.process.app.services.progress import (
    ProcessObserver,
)
from src.apps.core.downloader.process.app.services.progress_reader import (
    ProgressReaderService,
)
from src.apps.core.downloader.process.app.services.samples import LiveProgress
from src.apps.core.downloader.process.infra.redis.store import (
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
        ProgressReaderService,
        provides=IProgressReaderService,
        scope=Scope.REQUEST,
    )
