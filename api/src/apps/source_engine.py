"""Private optional extraction process for a residential network."""

from aiohttp import web
from dishka import Provider, Scope, from_context, make_async_container, provide

from src.config.settings import Runtime, load_settings
from src.modules.sources.app.edge import EdgeExtraction
from src.modules.sources.infra.edge_http import EdgeGateway
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import ExtractorEngine, IEdgeExtraction
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.interfaces import ArtifactFiles


class EngineProvider(Provider):
    scope = Scope.APP
    runtime = from_context(Runtime)
    engine = provide(ExtractorProcess, provides=ExtractorEngine)
    files = provide(LocalArtifacts, provides=ArtifactFiles)
    extraction = provide(EdgeExtraction, provides=IEdgeExtraction)
    gateway = provide(EdgeGateway)


async def compose(config: Runtime):
    container = make_async_container(
        EngineProvider(), context={Runtime: config}
    )
    gateway = await container.get(EdgeGateway)

    async def close(app):
        await container.close()

    gateway.app.on_cleanup.append(close)
    return gateway.app


def main():
    settings = load_settings().source_engine
    if settings.service_key is None:
        raise RuntimeError("Configure source_engine.service_key in config.yml")
    config = Runtime(
        service_key=settings.service_key,
        artifact_root=settings.artifact_root,
        max_bytes=settings.max_bytes,
        source_fragment_concurrency=settings.source_fragment_concurrency,
        release=settings.release,
    )
    web.run_app(
        compose(config),
        host="127.0.0.1",
        port=settings.port,
        access_log=None,
        handler_cancellation=True,
    )


if __name__ == "__main__":
    main()
