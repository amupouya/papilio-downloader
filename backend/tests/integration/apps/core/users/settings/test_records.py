from os import environ

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.core.config import RedisConfig
from papilio.infra.db.transaction import transaction

from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.core.users.settings.app.interfaces.cache import (
    IUserSettingsCache,
)
from src.apps.core.users.settings.app.interfaces.records import (
    IUserSettings,
    IUserSettingsReaderService,
)
from src.apps.core.users.settings.domain.dtos.records import UserSettingsPatch
from src.apps.core.users.settings.domain.options import DownloadMode
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.locales import TelegramLocale

pytestmark = pytest.mark.integration


@pytest.fixture
def app(pg: DownloaderSettings) -> FastAPI:
    if redis := environ.get("PAPILIO_TEST_REDIS_URL"):
        pg.redis = RedisConfig(
            url=redis,
            max_connections=4,
            socket_timeout=3,
            socket_connect_timeout=3,
            health_check_interval=0,
        )
    return create_api_app(pg)


async def test_defaults_cache_and_choices_are_independent(
    app: FastAPI, client: AsyncClient
) -> None:
    del client
    container = app.state.dishka_container
    cache = await container.get(IUserSettingsCache)
    async with container() as scope:
        starts = await scope.get(IUserStart)
        reader = await scope.get(IUserSettingsReaderService)
        writer = await scope.get(IUserSettings)
        user = await starts.register(
            BotUserStart(
                telegram_user_id=720010101, first_name="Settings owner"
            )
        )
        other = await starts.register(
            BotUserStart(telegram_user_id=720010102, first_name="Other owner")
        )
        initial = await reader.read(user.id)
        assert initial.language is None
        assert initial.video_format is OutputFormat.VIDEO_720
        assert initial.audio_format is OutputFormat.AUDIO
        assert initial.output_format is OutputFormat.ORIGINAL

        if environ.get("PAPILIO_TEST_REDIS_URL"):
            assert await cache.find(user.id) is not None

        await writer.save(
            user.id, UserSettingsPatch(language=TelegramLocale.RUSSIAN)
        )
        assert await cache.find(user.id) is None
        await writer.save(
            user.id, UserSettingsPatch(video_format=OutputFormat.VIDEO_1080)
        )
        await writer.save(
            user.id, UserSettingsPatch.from_output(OutputFormat.MP3_192)
        )

    async with container() as scope:
        reader = await scope.get(IUserSettingsReaderService)
        writer = await scope.get(IUserSettings)
        current = await reader.read(user.id)
        assert current.language is TelegramLocale.RUSSIAN
        assert current.video_format is OutputFormat.VIDEO_1080
        assert current.output_format is OutputFormat.MP3_192
        assert (
            await reader.read(other.id)
        ).output_format is OutputFormat.ORIGINAL
        with pytest.raises(RuntimeError, match="discard settings"):
            async with transaction():
                await writer.save(
                    user.id, UserSettingsPatch(language=TelegramLocale.CHINESE)
                )
                assert (
                    await reader.read(user.id)
                ).language is TelegramLocale.CHINESE
                cached = await cache.find(user.id)
                if cached is not None:
                    assert cached.language is TelegramLocale.RUSSIAN
                raise RuntimeError("discard settings")
        assert (await reader.read(user.id)).language is TelegramLocale.RUSSIAN
        saved = await writer.save(
            user.id, UserSettingsPatch(mode=DownloadMode.VIDEO, language=None)
        )
        assert saved.language is None
        assert saved.output_format is OutputFormat.VIDEO_1080
        assert saved.audio_format is OutputFormat.MP3_192
