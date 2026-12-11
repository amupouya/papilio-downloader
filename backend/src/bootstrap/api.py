"""Compose the HTTP application using Papilio's native lifecycle."""

from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager

from dishka import Provider
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from papilio.api.application import create_app
from papilio.api.responses.envelope import APIResponse
from papilio_tasks.apps.lifecycle import Producers

from src.bootstrap.events import create_download_producer, create_nats_broker
from src.bootstrap.providers.infrastructure import infrastructure_providers
from src.downloads.api import router as downloads_router
from src.downloads.api import user_router as download_history_router
from src.settings.config import DownloaderSettings


async def _validation_error(
    _request: Request, error: Exception
) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    response = APIResponse.from_pydantic_error(error)
    content = response.model_dump(
        mode="json",
        exclude_defaults=True,
        exclude={"errors": {"__all__": {"input", "ctx"}}},
    )
    return JSONResponse(content, status_code=422)


def create_api_app(
    settings: DownloaderSettings,
    *,
    providers: Sequence[Provider] = (),
    routers: Sequence[APIRouter] = (),
) -> FastAPI:
    """Compose configured application modules with native HTTP discovery.

    Args:
        settings: Validated application settings.
        providers: Additional composition registrations.
        routers: Additional HTTP routers alongside discovered modules.
    Returns:
        The ASGI application with Papilio-owned dependency cleanup.
    """
    broker = (
        create_nats_broker(settings) if settings.nats is not None else None
    )
    producer = create_download_producer(broker) if broker is not None else None
    producers = Producers(producer) if producer is not None else Producers()
    if "src.apps.core" in settings.app.modules:
        routers = (downloads_router, download_history_router, *routers)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        async with producers(app):
            if producer is not None:
                await producer.start()
            yield

    app = create_app(
        settings,
        providers=(
            *infrastructure_providers(settings, broker=broker),
            *providers,
        ),
        routers=routers,
        lifespan=lifespan,
        middleware=[],
        exception_handlers={RequestValidationError: _validation_error},
        docs_url=None,
        openapi_url=None,
    )
    return app
