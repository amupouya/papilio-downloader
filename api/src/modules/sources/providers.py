from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.source_auth.interfaces import ISourceSessions
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    ISourceTransfers,
    MediaNormalizer,
)


class SourceProvider(Provider):
    scope = Scope.APP
    direct = provide(DirectTransfer, provides=DirectFileEngine)
    process = provide(ExtractorProcess)
    extractor = alias(ExtractorProcess, provides=ExtractorEngine)
    normalizer = alias(ExtractorProcess, provides=MediaNormalizer)

    @provide(scope=Scope.REQUEST)
    def transfers(
        self,
        direct: DirectFileEngine,
        extractor: ExtractorEngine,
        normalizer: MediaNormalizer,
        config: Runtime,
        sessions: ISourceSessions,
    ) -> ISourceTransfers:
        return SourceTransfers(direct, extractor, normalizer, config, sessions)
