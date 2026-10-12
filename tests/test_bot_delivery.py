import hashlib
from uuid import uuid4

import pytest
from pydantic import SecretStr

from downloader_bot.app.delivery import DocumentDelivery
from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.artifacts import SharedArtifactReader
from downloader_contracts.api import DeliveryRequest, DeliveryResult


@pytest.mark.parametrize("valid", [True, False])
async def test_telegram_transport_receives_only_verified_artifacts(
    tmp_path, valid
):
    request = DeliveryRequest(
        id=uuid4(), token=uuid4(), owner_id=123, filename="audio.m4a", bytes=8
    )
    path = tmp_path / f"{request.id}-{request.token}.dat"
    path.write_bytes(b"original")
    path.with_suffix(".sha256").write_text(
        hashlib.sha256(b"original" if valid else b"tampered").hexdigest()
    )

    class Telegram:
        calls = 0

        async def send_file(self, owner, file, filename, caption):
            assert owner == request.owner_id
            assert file.read_bytes() == b"original"
            assert filename == request.filename
            self.calls += 1
            return DeliveryResult(outcome="unknown")

    telegram = Telegram()
    settings = BotSettings(
        token=SecretStr("test-only"),
        service_key=SecretStr("x" * 32),
        artifact_root=tmp_path,
    )
    result = await DocumentDelivery(
        SharedArtifactReader(settings), telegram
    ).send(request)
    assert result.outcome == ("unknown" if valid else "rejected")
    assert telegram.calls == int(valid)


def test_gateway_accepts_verified_file_above_retired_twenty_mb_limit(
    tmp_path,
):
    request = DeliveryRequest(
        id=uuid4(),
        token=uuid4(),
        owner_id=123,
        filename="video.mp4",
        bytes=21_000_000,
    )
    path = tmp_path / f"{request.id}-{request.token}.dat"
    with path.open("wb") as media:
        media.truncate(request.bytes)
    with path.open("rb") as media:
        checksum = hashlib.file_digest(media, "sha256").hexdigest()
    path.with_suffix(".sha256").write_text(checksum)
    settings = BotSettings(
        token=SecretStr("test-only"),
        service_key=SecretStr("x" * 32),
        artifact_root=tmp_path,
    )
    assert SharedArtifactReader(settings).verified_path(request) == path
    restricted = settings.model_copy(update={"max_bytes": 20_000_000})
    assert SharedArtifactReader(restricted).verified_path(request) is None
    oversized = request.model_copy(update={"bytes": 50_000_001})
    assert SharedArtifactReader(settings).verified_path(oversized) is None
