import pytest
from pydantic import ValidationError

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.bot import create_bot


def test_cloud_transport_rejects_large_files():
    with pytest.raises(ValidationError):
        BotSettings(token="test", service_key="x" * 32, max_bytes=60_000_000)


@pytest.mark.asyncio
async def test_local_transport_routes_to_private_endpoint():
    settings = BotSettings(
        token="123456:abc",
        service_key="x" * 32,
        max_bytes=2_000_000_000,
        telegram_api_url="http://telegram-api:8081",
        upload_seconds=600,
    )
    bot = create_bot(settings)
    try:
        assert bot.session.api.api_url(bot.token, "getMe").startswith(
            "http://telegram-api:8081/"
        )
        assert bot.session.timeout == 600
        assert not bot.session.api.is_local
    finally:
        await bot.session.close()
