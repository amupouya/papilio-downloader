from dishka import Provider, Scope, alias, provide

from src.config.settings import Runtime
from src.modules.source_auth.interfaces import ISourceSessions
from src.modules.sources.app.transfers import SourceTransfers
from src.modules.sources.infra.catalogue import CatalogueProcess
from src.modules.sources.infra.direct import DirectTransfer
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.infra.remote import (
    RemoteExtractor,
    UnknownRemoteExtractor,
)
from src.modules.sources.infra.search_http import SearchEngineClient
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    IHeavySourceWork,
    IMusicSources,
    IPlatformSearch,
    ISourceCatalogue,
    ISourceMetadata,
    ISourceTransfers,
    MediaNormalizer,
    RemoteExtractorEngine,
    UnknownExtractorEngine,
)


class SourceProvider(Provider):
    scope = Scope.APP
    search = provide(SearchEngineClient, provides=IPlatformSearch)

    @provide
    def catalogue_process(self, process: ExtractorProcess) -> CatalogueProcess:
        return CatalogueProcess(process.heavy_slots)

    catalogue = alias(CatalogueProcess, provides=ISourceCatalogue)
    music_sources = alias(CatalogueProcess, provides=IMusicSources)
    metadata = alias(CatalogueProcess, provides=ISourceMetadata)
    direct = provide(DirectTransfer, provides=DirectFileEngine)
    remote = provide(RemoteExtractor, provides=RemoteExtractorEngine)
    unknown = provide(UnknownRemoteExtractor, provides=UnknownExtractorEngine)
    process = provide(ExtractorProcess)
    heavy = alias(ExtractorProcess, provides=IHeavySourceWork)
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
        remote: RemoteExtractorEngine,
        unknown: UnknownExtractorEngine,
        heavy: IHeavySourceWork,
    ) -> ISourceTransfers:
        return SourceTransfers(
            direct,
            extractor,
            normalizer,
            config,
            sessions,
            remote,
            unknown,
            heavy,
        )
