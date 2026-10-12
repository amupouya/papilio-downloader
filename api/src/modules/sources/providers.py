from dishka import Provider, Scope, provide

from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    ISourceTransfers,
)


class SourceProvider(Provider):
    scope = Scope.APP
    direct = provide(DirectTransfer, provides=DirectFileEngine)
    extractor = provide(ExtractorProcess, provides=ExtractorEngine)
    transfers = provide(SourceTransfers, provides=ISourceTransfers)
