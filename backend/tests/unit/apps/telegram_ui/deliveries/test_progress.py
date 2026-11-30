from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import EditMessageText
from pydantic import SecretStr

from scripts.seed.telegram.data import load_interaction
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle
from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.deliveries.infra.aiogram.progress import (
    TelegramProgressCards,
)
from src.apps.telegram_ui.interaction.tg.bindings import DeliveryPick

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("legacy", [False, True])
async def test_card_uses_native_eta_and_skips_repeated_frames(
    monkeypatch: pytest.MonkeyPatch, legacy: bool
) -> None:
    edits: list[EditMessageText] = []
    bodies: list[str] = []
    session = AiohttpSession()

    async def edit_message(
        bot: Bot, method: EditMessageText, timeout: int | None = None
    ) -> bool:
        assert method.text is not None
        edits.append(method)
        bodies.append(method.text)
        if legacy and "<tg-time" in method.text:
            raise TelegramBadRequest(method, 'Unsupported start tag "tg-time"')
        return True

    monkeypatch.setattr(session, "make_request", edit_message)
    cards = TelegramProgressCards(session)
    access = TelegramBotAccess(SecretStr("123456:test-token"), None)
    message = DeliveryMessage(
        102,
        9001,
        70,
        access,
        load_interaction().texts,
        TelegramButtonAppearance(style=ButtonStyle.SUCCESS),
    )
    delivery = PendingDelivery(message, 0, 1, 100)
    sample = TransferProgress(1, 1000, 400, 400, 50.0, 50.0, datetime.now(UTC))

    await cards.pending(delivery, sample)
    await cards.pending(delivery, sample)
    assert len(edits) == (2 if legacy else 1)
    assert '<tg-time unix="' in bodies[0]
    assert 'format="r"' in bodies[0]
    assert "12 ثانیه" in bodies[-1]
    assert ("<tg-time" not in bodies[-1]) is legacy

    conversion = replace(
        sample, converting_until=sample.observed_at + timedelta(minutes=2)
    )
    await cards.pending(delivery, conversion)
    assert "در حال تبدیل فایل 1" in bodies[-1]
    assert "ثانیه" not in bodies[-1] and "٪" not in bodies[-1]

    await cards.sending(message)
    await cards.finished(message, DeliveryStatus.SENT, 1)
    await cards.pending(delivery, sample)
    assert "ارسال به چت" in bodies[-2]
    assert "ارسال شد" in bodies[-1]
    assert all(edit.message_id == 70 for edit in edits)
    for edit in edits:
        assert edit.reply_markup is not None
        button = edit.reply_markup.inline_keyboard[0][0]
        assert button.callback_data == DeliveryPick(id=102).pack()
        assert button.style == ButtonStyle.SUCCESS
