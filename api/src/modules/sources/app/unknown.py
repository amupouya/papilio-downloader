"""Unauthenticated page extraction through a dedicated network route."""

from downloader_contracts.engine import ExtractionRequest
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.interfaces import (
    ExtractorEngine,
    IExtractionRoute,
    Progress,
)


class UnknownExtraction:
    def __init__(self, engine: ExtractorEngine, route: IExtractionRoute):
        self.engine, self.route = engine, route

    def ready(self) -> bool:
        return self.route.ready()

    async def execute(
        self, request: ExtractionRequest, progress: Progress
    ) -> SourceFile:
        validate_url(request.url)
        if request.cookies is not None:
            raise TransferFailed("source_auth_unavailable")
        if source_platform(request.url) is not None:
            raise TransferFailed("unsupported_source")
        if not self.ready():
            raise TransferFailed("source_engine_unavailable")
        return await self.engine.download(
            str(request.id),
            str(request.token),
            request.url,
            progress,
            profile=request.profile,
        )
