import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from anyio import to_thread

from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.gallerydl.instagram import instagram_request
from src.shared.infra.gallerydl.worker import extract
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.network import PublicURL

pytestmark = pytest.mark.integration


async def test_story_transport_preserves_unsafe_destination(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def reject(*args: object, **kwargs: object) -> ClientResponse:
        raise PublicHTTPError(HTTPFailure.UNSAFE_DESTINATION)

    async with ClientSession() as session:
        # Reach native profile lookup without an external connection.
        http = PublicHTTPClient(session, PublicURL())
        monkeypatch.setattr(session, "request", reject)
        with pytest.raises(ExtractionError, match="^unsafe_destination$"):
            await to_thread.run_sync(
                extract,
                http,
                instagram_request("stories/nasa/", subcategory="stories"),
            )


async def test_story_reports_a_provider_login_requirement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def unauthorized(_: web.Request) -> web.Response:
        return web.Response(status=401)

    fixture = web.Application()
    fixture.router.add_get("/", unauthorized)
    async with TestServer(fixture) as server, ClientSession() as session:
        request = session.request

        async def reply(*args: object, **kwargs: object) -> ClientResponse:
            return await request("GET", server.make_url("/"))

        monkeypatch.setattr(session, "request", reply)
        with pytest.raises(
            ExtractionError, match="^source_authentication_required$"
        ):
            await to_thread.run_sync(
                extract,
                PublicHTTPClient(session, PublicURL()),
                instagram_request("stories/nasa/", subcategory="stories"),
            )
