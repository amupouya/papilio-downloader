"""Compose the HTTP application using Papilio's native lifecycle."""

from collections.abc import Sequence

from dishka import Provider
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from papilio.api.application import create_app
from papilio.api.responses.envelope import APIResponse

from src.bootstrap.providers.infrastructure import infrastructure_providers
from src.settings.config import DownloaderSettings

health_router = APIRouter()


@health_router.get("/healthz", include_in_schema=False)
async def health() -> dict[str, str]:
    """Report HTTP liveness for the container probe."""
    return {"status": "ok"}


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

    app = create_app(
        settings,
        providers=(*infrastructure_providers(settings), *providers),
        routers=(health_router, *routers),
        middleware=[],
        exception_handlers={RequestValidationError: _validation_error},
        docs_url=None,
        openapi_url=None,
    )
    return app
