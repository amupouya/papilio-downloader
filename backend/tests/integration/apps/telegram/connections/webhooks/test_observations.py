from collections.abc import Awaitable, Callable

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.telegram.connections.webhooks.app.interfaces import (
    observations as queries,
)
from src.apps.telegram.connections.webhooks.domain.results import (
    observations as results,
)

from ...conftest import BotPeer, prepare_bot

pytestmark = pytest.mark.integration


async def test_webhook_status_separates_empty_and_failed_reads(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    token = "123456706:webhook-observation"
    bot_id = await prepare_bot(app, token)
    headers = await authorize_admin(app, client, "09120000991", True)
    path = f"/admin/telegram/bots/{bot_id}/webhook"
    observed = await client.get(path, headers=headers)
    assert observed.status_code == 200
    assert observed.json()["data"]["registered"] is False
    assert (
        await client.get("/admin/telegram/bots/1/webhook", headers=headers)
    ).status_code == 404

    bot_peer.unavailable.add("getWebhookInfo")
    async with app.state.dishka_container() as scope:
        query = await scope.get(queries.IWebhookObservationReaderService)
        failure = await query.current(bot_id)
    assert failure is results.WebhookObservationFailure.UNCONFIRMED

    response = await client.get(path, headers=headers)
    assert response.status_code == 502
    assert "data" not in response.json()
    assert response.json()["error"]["message_code"] == failure.value
    assert token not in response.text

    bot_peer.unavailable.clear()
    bot_peer.rejected.add("getWebhookInfo")
    rejected = await client.get(path, headers=headers)
    assert rejected.status_code == 502
    assert "data" not in rejected.json()
    assert rejected.json()["error"]["message_code"] == (
        results.WebhookObservationFailure.REJECTED.value
    )
    assert token not in rejected.text
