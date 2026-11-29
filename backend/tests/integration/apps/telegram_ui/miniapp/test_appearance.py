from collections.abc import Awaitable, Callable
from io import BytesIO
from os import environ
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.core.config import RedisConfig
from PIL import Image

from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.appearance.miniapp.app.interfaces.cache import (
    IMiniAppAppearanceCache,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings

from ...telegram.conftest import (
    BotPeer,
    prepare_bot,
)
from ...telegram.conftest import authorize_admin as authorize_admin
from ...telegram.conftest import bot_peer as bot_peer
from .test_downloads import launch

pytestmark = pytest.mark.integration


@pytest.fixture
def app(pg: DownloaderSettings, tmp_path: Path, bot_peer: BotPeer) -> FastAPI:
    if redis := environ.get("PAPILIO_TEST_REDIS_URL"):
        pg.redis = RedisConfig(
            url=redis,
            max_connections=4,
            socket_timeout=3,
            socket_connect_timeout=3,
            health_check_interval=0,
        )
    pg.storage.path = str(tmp_path / "storage")
    pg.storage.temp_dir = str(tmp_path / "temporary")
    return create_api_app(pg, providers=(bot_peer.provider(),))


async def test_appearance_is_saved_per_bot_and_logo_is_session_scoped(
    app: FastAPI,
    client: AsyncClient,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    admin = await authorize_admin(app, client, "09120000877", True)
    viewer = await authorize_admin(app, client, "09120000878", False)
    token = "123456871:mini-app-appearance-test"
    bot = await prepare_bot(app, token)
    other = await prepare_bot(app, "123456872:mini-app-appearance-test")
    viewer_id = 671123875
    async with app.state.dishka_container() as scope:
        storage = await scope.get(IStorageConfigService)
        await storage.save(StorageConfigWrite(backend=StorageBackend.LOCAL))
        users = await scope.get(IUserStart)
        await users.register(
            BotUserStart(telegram_user_id=viewer_id, first_name="Reader")
        )

    own = f"/admin/telegram/bots/{bot}/mini-app/appearance"
    foreign = f"/admin/telegram/bots/{other}/mini-app/appearance"
    public = f"/telegram/bots/{bot}/mini-app"
    assert (await client.get(own)).status_code == 401
    assert (await client.get(own, headers=viewer)).status_code == 403
    assert (await client.get(own, headers=admin)).json()["data"][
        "template"
    ] == "focus"

    image = BytesIO()
    Image.new("RGB", (24, 16), "navy").save(image, format="PNG")
    upload = await client.post(
        f"/admin/telegram/bots/{bot}/content/images",
        params={"original_name": "logo.png", "mime_type": "image/png"},
        content=image.getvalue(),
        headers=admin,
    )
    assert upload.status_code == 201, upload.text
    path = upload.json()["data"]["path"]
    branding = {
        "template": "studio",
        "brand_name": "Wings",
        "tagline": "Music and film",
        "accent": "#237669",
        "light_background": "#F3F0E6",
        "dark_background": "#171929",
        "logo": path,
    }
    assert (
        await client.put(foreign, headers=admin, json=branding)
    ).status_code == 400
    forged = {**branding, "logo": path.replace(f"/{bot}/", f"/{other}/")}
    assert (
        await client.put(foreign, headers=admin, json=forged)
    ).status_code == 404
    invalid = {**branding, "accent": "url(https://example.test)"}
    assert (
        await client.put(own, headers=admin, json=invalid)
    ).status_code == 422
    saved = await client.put(own, headers=admin, json=branding)
    assert saved.status_code == 200, saved.text
    assert saved.json()["data"] == branding
    assert (await client.get(own, headers=admin)).json()["data"] == branding
    cache = await app.state.dishka_container.get(IMiniAppAppearanceCache)
    if environ.get("PAPILIO_TEST_REDIS_URL"):
        cached = await cache.find(bot)
        assert cached is not None
        assert cached.brand_name == "Wings"
    assert (await client.get(foreign, headers=admin)).json()["data"][
        "logo"
    ] is None

    auth = await client.post(
        f"{public}/session", json={"init_data": launch(token, viewer_id)}
    )
    assert auth.status_code == 200, auth.text
    headers = {"Authorization": f"Bearer {auth.json()['data']['token']}"}
    assert (await client.get(f"{public}/appearance/logo")).status_code == 401
    appearance = await client.get(f"{public}/appearance", headers=headers)
    assert appearance.status_code == 200, appearance.text
    public_branding = {
        key: value for key, value in branding.items() if key != "logo"
    }
    assert appearance.json()["data"] == {**public_branding, "has_logo": True}
    assert not (
        await client.get(
            f"/telegram/bots/{other}/mini-app/appearance", headers=headers
        )
    ).is_success
    logo = await client.get(f"{public}/appearance/logo", headers=headers)
    assert logo.content == image.getvalue()
    assert logo.headers["content-type"] == "image/png"

    cleared = await client.put(
        own, headers=admin, json={"template": "compact"}
    )
    assert cleared.status_code == 200, cleared.text
    assert await cache.find(bot) is None
    assert (
        await client.get(f"{public}/appearance/logo", headers=headers)
    ).status_code == 404
    current = (
        await client.get(f"{public}/appearance", headers=headers)
    ).json()["data"]
    assert current["template"] == "compact"
    assert current["brand_name"] is None
    assert current["has_logo"] is False
