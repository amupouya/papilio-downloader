"""Compose the HTTP application using Papilio's native lifecycle."""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from dishka import Provider
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from papilio.api.application import create_app
from papilio.api.responses.envelope import APIResponse

from src.bootstrap.events import events_producer
from src.bootstrap.providers.infrastructure import infrastructure_providers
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

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with events_producer(settings):
            yield

    app = create_app(
        settings,
        providers=(*infrastructure_providers(settings), *providers),
        routers=routers,
        middleware=[],
        lifespan=lifespan,
        exception_handlers={RequestValidationError: _validation_error},
        docs_url=None,
        openapi_url=None,
    )
    return app
