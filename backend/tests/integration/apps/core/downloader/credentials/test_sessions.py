from os import environ

import pytest
from papilio.core.config import RedisConfig
from pydantic import SecretStr

from src.apps.core.downloader.credentials.app.interfaces.cache import (
    IYouTubeCredentialCache,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
)
from src.apps.core.downloader.credentials.app.interfaces.storage import (
    ICredentialRecords,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.integration


def cookie(value: str) -> SecretStr:
    return SecretStr(
        "# Netscape HTTP Cookie File\n"
        f".youtube.com\tTRUE\t/\tTRUE\t0\tTEST\t{value}\n"
        ".example.org\tTRUE\t/\tTRUE\t0\tTEST\tout-of-scope\n"
    )


async def test_registration_replaces_ciphertext_and_invalidates_cache(
    pg: DownloaderSettings,
) -> None:
    if url := environ.get("PAPILIO_TEST_REDIS_URL"):
        pg.redis = RedisConfig(
            url=url,
            max_connections=2,
            socket_timeout=1,
            socket_connect_timeout=1,
            health_check_interval=10,
        )
    app = create_api_app(pg)
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        cache = await container.get(IYouTubeCredentialCache)
        async with container() as scope:
            service = await scope.get(IYouTubeCredentials)
            identifier = await service.register(cookie("first-value"))
        async with container() as scope:
            service = await scope.get(IYouTubeCredentials)
            value = (await service.load()).get_secret_value()
            assert "first-value" in value
            assert "out-of-scope" not in value
            repo = await scope.get(ICredentialRecords)
            ciphertext = await repo.ciphertext(DownloadChannel.YOUTUBE)
            assert ciphertext is not None and "first-value" not in ciphertext
            if url:
                assert await cache.find() == ciphertext
            assert await service.register(cookie("replacement")) == identifier
            assert await cache.find() is None
        async with container() as scope:
            service = await scope.get(IYouTubeCredentials)
            value = (await service.load()).get_secret_value()
            assert "replacement" in value and "first-value" not in value
