"""Private optional extraction process for a residential network."""

import os
from pathlib import Path

from aiohttp import web
from dishka import Provider, Scope, from_context, make_async_container, provide
from dotenv import load_dotenv
from pydantic import SecretStr

from src.config.settings import Runtime
from src.modules.sources.app.edge import EdgeExtraction
from src.modules.sources.infra.edge_http import EdgeGateway
from src.modules.sources.infra.extract import ExtractorProcess
from src.modules.sources.interfaces import ExtractorEngine
from src.modules.storage.infra.files import LocalArtifacts
from src.modules.storage.interfaces import ArtifactFiles


class EngineProvider(Provider):
    scope = Scope.APP
    runtime = from_context(Runtime)
    engine = provide(ExtractorProcess, provides=ExtractorEngine)
    files = provide(LocalArtifacts, provides=ArtifactFiles)
    extraction = provide(EdgeExtraction)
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
    load_dotenv(os.getenv("PD_ENV_FILE", ".env"))
    config = Runtime(
        service_key=SecretStr(os.environ["PD_SOURCE_ENGINE_KEY"]),
        artifact_root=Path(os.environ["PD_SOURCE_ENGINE_ARTIFACT_ROOT"]),
        max_bytes=int(os.getenv("PD_MAX_BYTES", "50000000")),
        release=os.getenv("PD_RELEASE", "development"),
    )
    web.run_app(
        compose(config),
        host="127.0.0.1",
        port=int(os.getenv("PD_SOURCE_ENGINE_PORT", "8091")),
        access_log=None,
        handler_cancellation=True,
    )


if __name__ == "__main__":
    main()
