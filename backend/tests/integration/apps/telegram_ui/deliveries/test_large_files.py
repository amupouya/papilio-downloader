from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.multipart import BodyPartReader
from aiohttp.test_utils import TestServer
from anyio.streams.file import FileReadStream
from dishka import Provider, Scope, provide
from pydantic import SecretStr

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.core.storage.files.domain.models.downloads import (
    FileDownload,
    FileDownloadMetadata,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramFileDelivery,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.delivery import (
    DeliveryFile,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.models.notices import (
    DeliveryNotices,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("local", "size_mib", "expected"),
    [
        (False, 51, DeliveryStatus.FAILED),
        (True, 51, DeliveryStatus.SENT),
        (True, 2001, DeliveryStatus.FAILED),
    ],
)
async def test_delivery_uses_the_configured_bot_api_limit(
    settings: DownloaderSettings,
    tmp_path: Path,
    local: bool,
    size_mib: int,
    expected: DeliveryStatus,
) -> None:
    token = "123456:fixture"
    filename = "original.bin"
    path = tmp_path / filename
    size = size_mib * 1024 * 1024
    if expected is DeliveryStatus.SENT:
        with path.open("wb") as stream:
            stream.truncate(size)
    else:
        path.touch()
    received = 0

    class Files:
        @asynccontextmanager
        async def open(self, id: int) -> AsyncGenerator[FileDownload]:
            metadata = FileDownloadMetadata(
                id, filename, "application/octet-stream", size, "", "", ""
            )
            async with await FileReadStream.from_path(path) as stream:
                yield FileDownload(metadata, stream)

    class Fixtures(Provider):
        files = provide(
            Files, provides=IFileDownload, scope=Scope.APP, override=True
        )

    async def send_document(request: web.Request) -> web.Response:
        nonlocal received
        assert request.match_info["token"] == token
        body = await request.multipart()
        async for part in body:
            assert isinstance(part, BodyPartReader)
            if part.filename == filename:
                while chunk := await part.read_chunk(256 * 1024):
                    received += len(chunk)
        return web.json_response(
            {
                "ok": True,
                "result": {
                    "message_id": 1,
                    "date": 1_800_000_000,
                    "chat": {"id": 42, "type": "private"},
                },
            }
        )

    telegram = web.Application()
    telegram.router.add_post("/bot{token}/sendDocument", send_document)
    async with TestServer(telegram) as server:
        if local:
            settings = DownloaderSettings.model_validate(
                settings.model_dump()
                | {"telegram_api": {"local_url": str(server.make_url("/"))}}
            )
        app = create_api_app(settings, providers=(Fixtures(),))
        async with app.router.lifespan_context(app):
            gateway = await app.state.dishka_container.get(
                ITelegramFileDelivery
            )
            result = await gateway.send(
                ReadyDelivery(
                    id=1,
                    profile_id=1,
                    chat_id=42,
                    access=TelegramBotAccess(SecretStr(token), None),
                    files=(DeliveryFile(1, 1, DownloadChannel.PH),),
                    incomplete=False,
                    notices=DeliveryNotices(failed=""),
                )
            )
    assert result.status is expected
    if expected is DeliveryStatus.SENT:
        assert received == size
        (confirmation,) = result.confirmed
        assert confirmation.size_bytes == size
    else:
        assert received == 0
        assert not result.confirmed
