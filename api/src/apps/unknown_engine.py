"""Standalone unknown-page engine; only private Unix IPC is exposed."""

import os

from aiohttp import web
from dishka import Provider, Scope, from_context, make_async_container, provide
from papilio.core.config import get_settings

from src.config.settings import Runtime
from src.config.unknown_engine import UnknownEngineSettings, UnknownSettings
from src.modules.sources.app.unknown import UnknownExtraction
from src.modules.sources.infra.edge_http import EdgeGateway
from src.modules.sources.infra.unknown_extract import UnknownExtractorProcess
from src.modules.sources.infra.warp_readiness import WarpReadiness
from src.modules.sources.interfaces import (
    ExtractorEngine,
    IEdgeExtraction,
    IExtractionRoute,
)
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.infra.transient_workspace import TransientWorkspace
from src.modules.storage.interfaces import ArtifactFiles


class UnknownEngineProvider(Provider):
    scope = Scope.APP
    runtime = from_context(Runtime)
    settings = from_context(UnknownEngineSettings)
    engine = provide(UnknownExtractorProcess, provides=ExtractorEngine)
    files = provide(LocalArtifacts, provides=ArtifactFiles)
    extraction = provide(UnknownExtraction, provides=IEdgeExtraction)
    gateway = provide(EdgeGateway)

    @provide
    def route(self, settings: UnknownEngineSettings) -> IExtractionRoute:
        return WarpReadiness(settings.readiness)


async def compose(settings: UnknownEngineSettings):
    workspace = TransientWorkspace(settings.artifact_root)
    workspace.reset()
    config = Runtime(
        service_key=settings.service_key,
        artifact_root=settings.artifact_root,
        max_bytes=settings.max_bytes,
        transfer_seconds=settings.transfer_seconds,
        source_fragment_concurrency=settings.source_fragment_concurrency,
        release=settings.release,
    )
    container = make_async_container(
        UnknownEngineProvider(),
        context={Runtime: config, UnknownEngineSettings: settings},
    )
    try:
        gateway = await container.get(EdgeGateway)
    except BaseException:
        workspace.close()
        await container.close()
        raise

    settings.socket.parent.mkdir(parents=True, exist_ok=True)
    settings.socket.unlink(missing_ok=True)

    async def close(app):
        try:
            await container.close()
        finally:
            workspace.close()

    gateway.app.on_cleanup.append(close)
    return gateway.app


def main():
    settings = get_settings(UnknownSettings).unknown_engine
    os.umask(0o007)
    web.run_app(
        compose(settings),
        path=str(settings.socket),
        access_log=None,
        handler_cancellation=True,
        print=None,
    )


if __name__ == "__main__":
    main()
