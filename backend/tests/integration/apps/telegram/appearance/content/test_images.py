from collections.abc import Awaitable, Callable
from io import BytesIO
from pathlib import Path
from time import time

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from PIL import Image

from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.dtos.storage import (
    StorageConfigWrite,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangePipeline,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.messenger.webhooks import WebhookSecret

from ...conftest import BotPeer, complete_registration

pytestmark = pytest.mark.integration


@pytest.fixture
def app(pg: DownloaderSettings, tmp_path: Path, bot_peer: BotPeer) -> FastAPI:
    pg.storage.path = str(tmp_path / "storage")
    pg.storage.temp_dir = str(tmp_path / "temporary")
    pg.storage.max_file_size = 1024
    return create_api_app(pg, providers=(bot_peer.provider(),))


async def test_scoped_image_upload_preview_and_attachment(
    app: FastAPI,
    client: AsyncClient,
    bot_peer: BotPeer,
    authorize_admin: Callable[
        [FastAPI, AsyncClient, str, bool], Awaitable[dict[str, str]]
    ],
) -> None:
    headers = await authorize_admin(app, client, "09120000856", True)
    viewer = await authorize_admin(app, client, "09120000858", False)
    async with app.state.dishka_container() as scope:
        storage = await scope.get(IStorageConfigService)
        await storage.save(StorageConfigWrite(backend=StorageBackend.LOCAL))
    paths: list[str] = []
    for telegram_id in (123456731, 123456732):
        registration = await client.post(
            "/admin/telegram/bots",
            headers=headers,
            json={"token": f"{telegram_id}:isolated-test-token"},
        )
        assert registration.status_code == 202
        bot_id = await complete_registration(
            app, registration.json()["data"]["id"]
        )
        paths.append(f"/admin/telegram/bots/{bot_id}/content")
    first, second = paths
    before_upload = await client.get(first, headers=headers)
    file = BytesIO()
    Image.new("RGB", (24, 16), "navy").save(file, format="PNG")
    image = file.getvalue()
    upload = f"{first}/images?original_name=welcome.png&mime_type=image%2Fpng"
    assert (await client.post(upload, content=image)).status_code == 401
    assert (
        await client.post(upload, headers=viewer, content=image)
    ).status_code == 403
    rejected = await client.post(
        upload, headers=headers, content=b"not a photo"
    )
    assert rejected.status_code == 400
    too_big = await client.post(upload, headers=headers, content=b"x" * 1025)
    assert too_big.status_code == 413
    stored = await client.post(upload, headers=headers, content=image)
    assert stored.status_code == 201, stored.text
    path = stored.json()["data"]["path"]
    assert path.startswith(f"{first}/images/")
    after_upload = await client.get(first, headers=headers)
    assert (after_upload.status_code, after_upload.json()) == (
        before_upload.status_code,
        before_upload.json(),
    )
    assert (await client.get(path)).status_code == 401
    preview = await client.get(path, headers=headers)
    assert preview.headers["content-type"] == "image/png"
    assert preview.content == image
    assert preview.headers["x-content-type-options"] == "nosniff"
    forged = f"{second}/images/{path.rsplit('/', 1)[-1]}"
    assert (await client.get(forged, headers=headers)).status_code == 404
    assert (
        await client.put(
            second, headers=headers, json={"images": {"welcome": forged}}
        )
    ).status_code == 404
    payload = {"texts": {"welcome": "Hello"}, "images": {"welcome": path}}
    attached = await client.put(first, headers=headers, json=payload)
    assert attached.status_code == 200, attached.text
    view = (await client.get(first, headers=headers)).json()["data"]
    assert view == attached.json()["data"]
    assert view["texts"]["welcome"] == "Hello"
    assert "welcome_markdown" not in view["texts"]
    assert view["images"] == payload["images"]

    base = first.removesuffix("/content")
    inbox = await client.put(
        f"{base}/webhook/inbox",
        headers=headers,
        json={"base_url": "https://example.test"},
    )
    assert inbox.status_code == 202, inbox.text
    pipeline = await app.state.dishka_container.get(IWebhookChangePipeline)
    assert not await pipeline.apply(inbox.json()["data"]["id"])
    sender = 123344455
    actor = {"id": sender, "is_bot": False, "first_name": "Reader"}
    update = await client.post(
        f"{base.removeprefix('/admin')}/updates",
        headers={
            "X-Telegram-Bot-Api-Secret-Token": WebhookSecret.derive(
                "123456731:isolated-test-token"
            )
        },
        json={
            "update_id": 1,
            "message": {
                "message_id": 1,
                "date": int(time()),
                "chat": {"id": sender, "type": "private"},
                "from": actor,
                "text": "/start",
            },
        },
    )
    assert update.status_code == 204, update.text
    assert bot_peer.photos == [image]
    assert [method for method, _, _ in bot_peer.replies] == [
        "sendPhoto",
        "sendMessage",
    ]
