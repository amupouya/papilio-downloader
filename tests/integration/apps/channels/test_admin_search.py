import pytest
from dishka import Provider, Scope, provide
from httpx import ASGITransport, AsyncClient

from src.apps.channels.pinterest.search.app.interfaces.gateway import (
    IPinterestSearchGateway,
)
from src.apps.channels.pinterest.search.domain.results.pages import (
    SearchCursor as PinterestCursor,
)
from src.apps.channels.soundcloud.search.app.interfaces.gateway import (
    ISoundCloudSearchGateway,
)
from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor as SoundCloudCursor,
)
from src.apps.channels.youtube.search.app.interfaces.gateways import (
    IYouTubeSearchGateway,
)
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor as YouTubeCursor,
)
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchItem,
    SourcePage,
)
from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.records import RoleCreate
from src.apps.core.access.users.app.interfaces.commands import (
    IUserCreateCommand,
)
from src.apps.core.access.users.domain.dtos.records import UserCreate
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.media.search import MediaHit, MediaSearchPage

pytestmark = [pytest.mark.integration, pytest.mark.api]


class YouTubePages:
    async def first_page(self, query: str) -> SourcePage:
        assert query == "test query"
        return SourcePage(
            (SearchItem("chart", "Video", None, 34),),
            "upstream-token",
            "upstream-version",
        )

    async def next_page(self, cursor: YouTubeCursor) -> SourcePage:
        assert cursor.token == "upstream-token"
        return SourcePage((), None)


class PinterestPages:
    async def first_page(self, query: str) -> MediaSearchPage[PinterestCursor]:
        return MediaSearchPage(
            (MediaHit("42", "Pin", "https://www.pinterest.com/pin/42/"),),
            PinterestCursor("upstream-bookmark", query),
        )

    async def next_page(
        self, cursor: PinterestCursor
    ) -> MediaSearchPage[PinterestCursor]:
        assert cursor == PinterestCursor("upstream-bookmark", "test query")
        return MediaSearchPage((), None)


class SoundCloudPages:
    async def first_page(
        self, query: str
    ) -> MediaSearchPage[SoundCloudCursor]:
        assert query == "test query"
        return MediaSearchPage(
            (MediaHit("43", "Track", "https://soundcloud.com/a/track"),),
            SoundCloudCursor(
                "https://api-v2.soundcloud.com/search/tracks?offset=20",
                "upstream-client-id",
            ),
        )

    async def next_page(
        self, cursor: SoundCloudCursor
    ) -> MediaSearchPage[SoundCloudCursor]:
        assert cursor.client_id == "upstream-client-id"
        return MediaSearchPage((), None)


class Fixtures(Provider):
    scope = Scope.APP
    youtube = provide(
        YouTubePages, provides=IYouTubeSearchGateway, override=True
    )
    pinterest = provide(
        PinterestPages, provides=IPinterestSearchGateway, override=True
    )
    soundcloud = provide(
        SoundCloudPages, provides=ISoundCloudSearchGateway, override=True
    )


async def test_admin_search_auth_and_cursor_boundary(
    pg: DownloaderSettings,
) -> None:
    app = create_api_app(pg, providers=(Fixtures(),))
    mobile = "09120000703"
    password = "isolated-search-admin-password"
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client,
    ):
        async with app.state.dishka_container() as request:
            roles = await request.get(IRoleService)
            role = await roles.create(
                RoleCreate(key="search-routes", title="Search routes")
            )
            users = await request.get(IUserCreateCommand)
            await users.create(
                UserCreate(
                    first_name="Search",
                    last_name="Admin",
                    role_id=role.id,
                    mobile=mobile,
                    password=password,
                ),
                super_admin=True,
            )
            await users.create(
                UserCreate(
                    first_name="Search",
                    last_name="Unprivileged",
                    role_id=role.id,
                    mobile="09120000704",
                    password=password,
                ),
                super_admin=False,
            )
        auth = await client.post(
            "/admin/auth/tokens", json={"mobile": mobile, "password": password}
        )
        assert auth.status_code == 200, auth.text
        headers = {
            "Authorization": f"Bearer {auth.json()['data']['access_token']}"
        }
        restricted_auth = await client.post(
            "/admin/auth/tokens",
            json={"mobile": "09120000704", "password": password},
        )
        assert restricted_auth.status_code == 200, restricted_auth.text
        restricted = restricted_auth.json()["data"]["access_token"]
        forbidden = await client.get(
            "/admin/channels/youtube/search",
            headers={"Authorization": f"Bearer {restricted}"},
            params={"query": "test query"},
        )
        assert forbidden.status_code == 403
        for channel, title in (
            ("youtube", "Video"),
            ("pinterest", "Pin"),
            ("soundcloud", "Track"),
        ):
            path = f"/admin/channels/{channel}/search"
            unauthorized = await client.get(path, params={"query": "test"})
            assert unauthorized.status_code == 401
            invalid = await client.get(
                path, headers=headers, params={"query": " "}
            )
            assert invalid.status_code == 422
            first = await client.get(
                path, headers=headers, params={"query": " test query "}
            )
            assert first.status_code == 200, first.text
            assert first.json()["data"][0]["title"] == title
            assert "upstream-" not in first.text
            cursor = first.json()["meta"]["next_cursor"]
            continued = await client.get(
                f"{path}/continuation",
                headers=headers,
                params={"cursor": cursor},
            )
            assert continued.status_code == 200, continued.text
            assert continued.json() == {
                "success": True,
                "data": [],
                "meta": {"next_cursor": None},
            }
            broken = await client.get(
                f"{path}/continuation",
                headers=headers,
                params={"cursor": cursor[:10]},
            )
            assert broken.status_code == 400
        wrong_source = await client.get(
            "/admin/channels/youtube/search/continuation",
            headers=headers,
            params={"cursor": cursor},
        )
        assert wrong_source.status_code == 400
