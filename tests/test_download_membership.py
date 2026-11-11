import asyncio
import time
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from aiogram.types import CallbackQuery, Chat, Message, User
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.backend import Backend
from downloader_bot.infra.reminders import ReminderTransport
from downloader_bot.infra.telegram import keyboard
from downloader_bot.presentation import error_screen
from downloader_bot.routers.downloads import Updates
from downloader_bot.routers.membership import MembershipUpdates
from downloader_contracts.access import DOWNLOAD_CHANNEL, DownloadAccessView
from downloader_contracts.reminders import MembershipResult
from src.config.settings import Runtime
from src.modules.downloads.app.access import DownloadAccess
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.infra.membership import DownloadMembershipGateway
from src.modules.downloads.interfaces import (
    IDownloadAccess,
    IDownloadCommands,
    IDownloadQueries,
)
from src.modules.downloads.routers.http import router as downloads_router
from src.modules.playlists.app.sharing import IPlaylistSharing
from src.modules.playlists.interfaces import IPlaylists
from src.modules.playlists.routers.http import router as playlists_router
from src.modules.playlists.routers.sharing import router as sharing_router


def constant(value):
    def provide_value():
        return value

    return provide_value


@pytest.fixture
async def boundary():
    config = Runtime(
        service_key="x" * 32, required_download_channel=DOWNLOAD_CHANNEL
    )
    membership = SimpleNamespace(
        membership=AsyncMock(return_value=MembershipResult(status="nonmember"))
    )
    access = DownloadAccess(membership, config)
    commands = SimpleNamespace(admit=AsyncMock(), replay=AsyncMock())
    playlists = SimpleNamespace(
        download=AsyncMock(),
        download_new=AsyncMock(),
        retry_failed=AsyncMock(),
    )
    shares = SimpleNamespace(download=AsyncMock())
    provider = Provider(scope=Scope.APP)
    for value, port in [
        (config, Runtime),
        (access, IDownloadAccess),
        (commands, IDownloadCommands),
        (SimpleNamespace(), IDownloadQueries),
        (playlists, IPlaylists),
        (shares, IPlaylistSharing),
    ]:
        provider.provide(constant(value), provides=port)
    container = make_async_container(provider)
    app = FastAPI()
    for router in (downloads_router, playlists_router, sharing_router):
        app.include_router(router)
    setup_dishka(container, app)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
            headers={"X-Service-Key": "x" * 32},
        ) as client:
            yield client, membership, commands, playlists, shares
    finally:
        await container.close()


@pytest.mark.parametrize("status", ["nonmember", "ineligible", "unavailable"])
async def test_every_http_admission_is_denied_before_business_work(
    boundary, status
):
    client, membership, commands, playlists, shares = boundary
    membership.membership.return_value = MembershipResult(status=status)
    id = str(uuid4())
    cases = [
        (
            "/internal/jobs",
            {
                "owner_id": 123,
                "request_key": "new",
                "url": "https://example.com/file.mp4",
            },
        ),
        (f"/internal/library/123/{id}/replay", {"request_key": "replay"}),
        (
            f"/internal/playlists/123/{id}/download",
            {"request_key": "pl", "revision": 1},
        ),
        (
            f"/internal/playlists/123/{id}/download-new",
            {"request_key": "pl-new", "revision": 1},
        ),
        (f"/internal/playlists/123/retry/{id}", {"request_key": "retry"}),
        (
            "/internal/shared-playlists/123/" + "a" * 32 + "/download",
            {"request_key": "share", "revision": 1},
        ),
    ]
    for path, body in cases:
        result = await client.post(path, json=body)
        assert result.status_code in {404, 409}, (path, result.text)
        assert result.json()["detail"] == (
            "membership_unavailable"
            if status == "unavailable"
            else "membership_required"
        )
    assert membership.membership.await_count == len(cases)
    assert all(
        call.args == (123, DOWNLOAD_CHANNEL)
        for call in membership.membership.call_args_list
    )
    for port in (commands, playlists, shares):
        for method in vars(port).values():
            if isinstance(method, AsyncMock):
                method.assert_not_awaited()


async def test_leave_then_rejoin_is_checked_on_each_admission(boundary):
    client, membership, commands, *_ = boundary
    commands.admit.return_value = JobRecord(
        str(uuid4()), 123, "https://example.com/file.mp4", "queued"
    )
    body = {
        "owner_id": 123,
        "request_key": "one",
        "url": "https://example.com/file.mp4",
    }
    for status, expected in [
        ("member", 200),
        ("nonmember", 409),
        ("member", 200),
    ]:
        membership.membership.return_value = MembershipResult(status=status)
        assert (
            await client.post("/internal/jobs", json=body)
        ).status_code == expected
    assert commands.admit.await_count == 2


async def test_bad_service_key_cannot_probe_membership(boundary):
    client, membership, *_ = boundary
    assert (
        await client.get(
            "/internal/download-access/123", headers={"X-Service-Key": "wrong"}
        )
    ).status_code == 401
    membership.membership.assert_not_awaited()


async def test_disabled_policy_does_not_contact_telegram():
    membership = SimpleNamespace(membership=AsyncMock())
    access = DownloadAccess(membership, Runtime(service_key="x" * 32))
    await access.require(123)
    membership.membership.assert_not_awaited()
    with pytest.raises(Rejected, match="not_found"):
        await access.require(0)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503),
        httpx.Response(200, json={"status": "anything"}),
        httpx.Response(302, headers={"Location": "https://other.example"}),
    ],
)
async def test_gateway_never_authorizes_failed_or_invalid_checks(response):
    seen = []

    def handle(request):
        seen.append(request)
        return response

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handle),
        follow_redirects=False,
        trust_env=False,
    ) as client:
        gateway = DownloadMembershipGateway(
            client, Runtime(service_key="x" * 32)
        )
        assert (
            await gateway.membership(123, DOWNLOAD_CHANNEL)
        ).status == "unavailable"
    assert len(seen) == 1
    assert seen[0].headers["X-Service-Key"] == "x" * 32


async def test_membership_burst_has_bounded_io_and_one_admin_probe():
    active = peak = calls = 0

    async def member(channel, owner, **kwargs):
        nonlocal active, peak, calls
        assert channel == DOWNLOAD_CHANNEL and kwargs["request_timeout"] == 3
        calls += 1
        active += 1
        peak = max(peak, active)
        try:
            await asyncio.sleep(0.001)
            return SimpleNamespace(
                status="administrator" if owner == 1 else "member"
            )
        finally:
            active -= 1

    bot = SimpleNamespace(
        get_me=AsyncMock(return_value=SimpleNamespace(id=1)),
        get_chat_member=member,
    )
    transport = ReminderTransport(
        bot, BotSettings(token="test", service_key="x" * 32)
    )
    start = time.monotonic()
    checks = await asyncio.gather(
        *(
            transport.membership(1000 + n, DOWNLOAD_CHANNEL)
            for n in range(1000)
        )
    )
    assert all(check.status == "member" for check in checks)
    assert calls == 1001 and peak <= 8
    assert time.monotonic() - start < 4
    bot.get_me.assert_awaited_once()


def test_join_button_uses_url_and_has_fresh_check_action():
    markup = keyboard(error_screen("membership_required"))
    join, check = [row[0] for row in markup.inline_keyboard]
    assert (
        join.url == "https://t.me/porteghal_net" and join.callback_data is None
    )
    assert check.callback_data == "membership:check"


async def test_membership_error_survives_backend_translation():
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                409, json={"detail": "membership_unavailable"}
            )
        )
    ) as client:
        backend = Backend(
            client, BotSettings(token="test", service_key="x" * 32)
        )
        from downloader_bot.domain.errors import DownloadRequestFailed

        with pytest.raises(
            DownloadRequestFailed, match="membership_unavailable"
        ):
            await backend.request("POST", "/internal/jobs")


def callback(chat=123):
    return CallbackQuery(
        id="membership-query",
        from_user=User(id=123, is_bot=False, first_name="Test"),
        chat_instance="private-test",
        data="membership:check",
        message=Message(
            message_id=7,
            date=datetime.now(UTC),
            chat=Chat(id=chat, type="private"),
        ),
    )


async def test_membership_button_checks_actor_and_refreshes_after_join(
    monkeypatch,
):
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(Message, "answer", AsyncMock())
    remote = SimpleNamespace(
        download_access=AsyncMock(
            return_value=DownloadAccessView(
                channel=DOWNLOAD_CHANNEL, status="nonmember"
            )
        )
    )
    updates = MembershipUpdates(remote)
    await updates.check(callback(chat=456))
    remote.download_access.assert_not_awaited()
    await updates.check(callback())
    assert (
        Message.answer.call_args.kwargs["reply_markup"]
        .inline_keyboard[0][0]
        .url
        == "https://t.me/porteghal_net"
    )
    remote.download_access.return_value = DownloadAccessView(
        channel=DOWNLOAD_CHANNEL, status="member"
    )
    await updates.check(callback())
    assert "تأیید شد" in Message.answer.call_args.args[0]
    assert remote.download_access.await_count == 2


async def test_nonmember_input_never_reaches_options_or_clears_choice(
    monkeypatch,
):
    monkeypatch.setattr(Message, "answer", AsyncMock())
    remote = SimpleNamespace(
        download_access=AsyncMock(
            return_value=DownloadAccessView(
                channel=DOWNLOAD_CHANNEL, status="nonmember"
            )
        )
    )
    requests = SimpleNamespace(media_options=AsyncMock(), submit=AsyncMock())
    state = SimpleNamespace(clear=AsyncMock())
    await Updates(requests, None, access=remote).offer(
        callback().message, state, "https://example.com/file.mp4"
    )
    requests.media_options.assert_not_awaited()
    requests.submit.assert_not_awaited()
    state.clear.assert_not_awaited()
