from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from downloader_bot.app.delivery import DocumentDelivery
from downloader_contracts.api import DeliveryRequest, DeliveryResult


async def test_confirmed_reference_reuse_needs_no_local_artifact():
    files = SimpleNamespace(
        verified_path=Mock(side_effect=AssertionError("disk read"))
    )
    telegram = SimpleNamespace(
        send_file=AsyncMock(
            return_value=DeliveryResult(outcome="sent", message_id=42)
        )
    )
    request = DeliveryRequest(
        id=uuid4(),
        token=uuid4(),
        owner_id=123,
        filename="song.mp3",
        bytes=1234,
        telegram_file_id="confirmed-id",
    )
    result = await DocumentDelivery(files, telegram).send(request)
    assert result.outcome == "sent"
    files.verified_path.assert_not_called()
    assert telegram.send_file.call_args.kwargs["file_id"] == "confirmed-id"


async def test_unknown_reference_send_is_not_retried_as_an_upload():
    files = SimpleNamespace(
        verified_path=Mock(side_effect=AssertionError("disk read"))
    )
    telegram = SimpleNamespace(
        send_file=AsyncMock(return_value=DeliveryResult(outcome="unknown"))
    )
    request = DeliveryRequest(
        id=uuid4(),
        token=uuid4(),
        owner_id=123,
        filename="video.mp4",
        bytes=1234,
        telegram_file_id="confirmed-id",
    )
    result = await DocumentDelivery(files, telegram).send(request)
    assert result.outcome == "unknown"
    assert telegram.send_file.await_count == 1
    files.verified_path.assert_not_called()
