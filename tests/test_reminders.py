from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.methods import SendMessage
from pydantic import ValidationError

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.reminders import ReminderTransport
from downloader_contracts.reminders import ReminderPolicy, ReminderRequest
from src.modules.engagement.domain.policy import due_campaigns


def test_reminder_schedule_and_bounds():
    policy = ReminderPolicy(enabled=True, channel="@amupouya_portal")
    assert due_campaigns(policy, datetime(2026, 10, 23, 17, 29)) == []
    due = due_campaigns(policy, datetime(2026, 10, 23, 17, 30))
    assert [x[1] for x in due] == ["channel", "support"]
    assert due[0][3] == datetime(2026, 10, 24, 5, 30)
    assert len(due_campaigns(policy, datetime(2026, 10, 24, 18))) == 1
    assert due_campaigns(ReminderPolicy(), datetime(2026, 10, 23, 18)) == []
    with pytest.raises(ValidationError):
        ReminderPolicy(batch_size=1001)
    with pytest.raises(ValidationError):
        ReminderPolicy(enabled=True)
    with pytest.raises(ValidationError):
        ReminderPolicy(timezone="unknown")


def transport(status="left", admin="administrator"):
    bot = SimpleNamespace(
        get_me=AsyncMock(return_value=SimpleNamespace(id=1)),
        get_chat_member=AsyncMock(
            side_effect=[
                SimpleNamespace(status=admin),
                SimpleNamespace(status=status),
            ]
        ),
        send_message=AsyncMock(return_value=SimpleNamespace(message_id=42)),
    )
    settings = BotSettings(
        token="test", service_key="x" * 32, stars_enabled=True
    )
    return ReminderTransport(bot, settings), bot


@pytest.mark.parametrize(
    "status,expected",
    [("member", "skipped"), ("left", "sent"), ("kicked", "skipped")],
)
async def test_membership_rechecked_before_invite(status, expected):
    app, bot = transport(status)
    result = await app.send(
        ReminderRequest(
            owner_id=99, channel="@amupouya_portal", kind="channel"
        )
    )
    assert result.outcome == expected
    assert bot.send_message.await_count == (expected == "sent")
    if expected == "sent":
        kwargs = bot.send_message.call_args.kwargs
        assert kwargs["allow_paid_broadcast"] is False
        assert (
            kwargs["reply_markup"].inline_keyboard[-1][0].callback_data
            == "reminders:off"
        )


async def test_unknown_membership_never_means_nonmember():
    app, bot = transport(admin="member")
    assert (
        await app.membership(99, "@amupouya_portal")
    ).status == "unavailable"
    bot.get_chat_member.side_effect = TimeoutError()
    app.admin_checks.clear()
    assert (
        await app.membership(99, "@amupouya_portal")
    ).status == "unavailable"
    bot.send_message.assert_not_awaited()


@pytest.mark.parametrize(
    "failure,expected,blocked",
    [
        (TimeoutError(), "unknown", False),
        (
            TelegramForbiddenError(
                method=SendMessage(chat_id=99, text="x"), message="blocked"
            ),
            "failed",
            True,
        ),
        (
            TelegramRetryAfter(
                method=SendMessage(chat_id=99, text="x"),
                message="wait",
                retry_after=30,
            ),
            "retry",
            False,
        ),
    ],
)
async def test_transport_outcomes_do_not_retry_ambiguous_send(
    failure, expected, blocked
):
    app, bot = transport()
    bot.send_message.side_effect = failure
    result = await app.send(
        ReminderRequest(
            owner_id=99, channel="@amupouya_portal", kind="support"
        )
    )
    assert result.outcome == expected
    assert result.blocked == blocked
    assert bot.send_message.await_count == 1


async def test_gateway_authenticates_before_reminder_side_effects():
    from aiohttp.test_utils import TestClient, TestServer

    from downloader_bot.gateway import Gateway
    from downloader_contracts.reminders import ReminderResult

    transport = SimpleNamespace(
        send=AsyncMock(return_value=ReminderResult(outcome="sent", receipt=1))
    )
    settings = BotSettings(token="test", service_key="x" * 32)
    app = Gateway(None, None, settings, None, reminders=transport)
    body = {"owner_id": 123, "channel": "@amupouya_portal", "kind": "support"}
    async with TestClient(TestServer(app.app)) as client:
        assert (
            await client.post("/internal/reminders/send", json=body)
        ).status == 401
        assert (
            await client.post(
                "/internal/reminders/send",
                headers={"X-Service-Key": "x" * 32},
                json=dict(body, owner_id=-1),
            )
        ).status == 400
        transport.send.assert_not_awaited()
        assert (
            await client.post(
                "/internal/reminders/send",
                headers={"X-Service-Key": "x" * 32},
                json=body,
            )
        ).status == 200
        transport.send.assert_awaited_once()


async def test_stop_callback_uses_actual_private_chat_owner():
    from datetime import UTC, datetime

    from aiogram.types import CallbackQuery, Chat, Message, User

    from downloader_bot.routers.reminders import ReminderUpdates

    requests = SimpleNamespace(reminder_preference=AsyncMock())
    handler = ReminderUpdates(requests)
    bot = AsyncMock()
    user = User(id=99, is_bot=False, first_name="User")
    for chat_id, expected in [(123, 0), (99, 1)]:
        message = Message(
            message_id=1,
            date=datetime.now(UTC),
            chat=Chat(id=chat_id, type="private"),
        ).as_(bot)
        callback = CallbackQuery(
            id="test",
            from_user=user,
            chat_instance="test",
            data="reminders:off",
            message=message,
        ).as_(bot)
        await handler.stop(callback)
        assert requests.reminder_preference.await_count == expected
    requests.reminder_preference.assert_awaited_once_with(99, False)
