from asyncio import CancelledError
from unittest.mock import AsyncMock

import pytest
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from pydantic import SecretStr

from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram.connections.webhooks.domain.enums.observation import (
    WebhookObservationFailure,
)
from src.apps.telegram.connections.webhooks.infra.aiogram.observations import (
    TelegramWebhookReader,
)

pytestmark = pytest.mark.unit


async def test_provider_cancellation_is_not_recorded_as_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = AsyncMock(side_effect=CancelledError)
    monkeypatch.setattr(Bot, "__call__", request)
    access = TelegramBotAccess(SecretStr("123456706:observation"), None)
    async with AiohttpSession() as session:
        reader = TelegramWebhookReader(session)
        with pytest.raises(CancelledError):
            await reader.observe(access)
    request.assert_awaited_once()


async def test_invalid_sdk_token_is_a_rejection_without_network() -> None:
    access = TelegramBotAccess(SecretStr("bad-token"), None)
    async with AiohttpSession() as session:
        failure = await TelegramWebhookReader(session).observe(access)
    assert failure is WebhookObservationFailure.REJECTED
