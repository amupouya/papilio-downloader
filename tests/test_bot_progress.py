import asyncio
from uuid import uuid4

from aiohttp.test_utils import TestClient, TestServer
from pydantic import SecretStr

from downloader_bot.app.progress_messages import ProgressMessages
from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway
from downloader_bot.presentation import job_screen
from downloader_contracts.api import JobView, ProgressNotice, TransferProgress


async def test_progress_message_uses_authoritative_state_not_a_stale_push():
    id = uuid4()
    actual = JobView(
        id=id,
        status="completed",
        status_message_id=55,
        progress=TransferProgress(
            percent=100, completed_items=10, total_items=10
        ),
    )

    class Remote:
        async def get(self, owner, job):
            assert owner == 123 and job == str(id)
            return actual

    class Telegram:
        screens = []

        async def edit(self, owner, message, screen):
            assert owner == 123 and message == 55
            self.screens.append(screen)
            return True

    telegram = Telegram()
    progress = ProgressMessages(Remote(), telegram, job_screen)
    stale = ProgressNotice(
        owner_id=123, message_id=55, job=JobView(id=id, status="downloading")
    )
    assert await progress.update(stale)
    assert "فایل ارسال شد" in telegram.screens[0].text
    assert len(telegram.screens) == 1
    assert await progress.update(stale)
    assert len(telegram.screens) == 1


async def test_progress_cannot_edit_an_unrelated_message():
    actual = JobView(id=uuid4(), status="downloading", status_message_id=55)

    class Remote:
        async def get(self, owner, job):
            return actual

    class Telegram:
        async def edit(self, *args):
            raise AssertionError("An unrelated message must not be edited")

    progress = ProgressMessages(Remote(), Telegram(), job_screen)
    assert not await progress.update(
        ProgressNotice(owner_id=123, message_id=56, job=actual)
    )


def test_unknown_size_ui_shows_received_bytes_without_fake_percent():
    job = JobView(
        id=uuid4(),
        status="downloading",
        bytes=2_000_000,
        progress=TransferProgress(bytes=2_000_000, total_items=1),
    )
    screen = job_screen(job)
    assert "٪" not in screen.text
    assert "۲.۰ مگابایت" in screen.text


async def test_slow_telegram_edits_do_not_hold_transfer_or_grow_unbounded():
    blocked = asyncio.Event()

    class Progress:
        async def update(self, notice, force=False):
            await blocked.wait()
            return True

    settings = BotSettings(
        token=SecretStr("test-only"), service_key=SecretStr("x" * 32)
    )
    gateway = Gateway(None, None, settings, Progress())
    gateway.ready = True
    notice = ProgressNotice(
        owner_id=123,
        message_id=55,
        job=JobView(id=uuid4(), status="downloading"),
    )
    async with TestClient(TestServer(gateway.app)) as client:

        async def push():
            response = await client.post(
                "/internal/progress",
                json=notice.model_dump(mode="json"),
                headers={"X-Service-Key": "x" * 32},
            )
            assert response.status == 202
            return (await response.json())["accepted"]

        accepted = await asyncio.wait_for(
            asyncio.gather(*(push() for _ in range(40))), timeout=2
        )
        assert sum(accepted) == 16
        assert len(gateway.progress_tasks) == 16
        assert (await client.get("/health")).status == 200
    assert not gateway.progress_tasks


async def test_throttled_last_change_is_painted_without_a_new_push():
    actual = JobView(
        id=uuid4(),
        status="downloading",
        status_message_id=55,
        progress=TransferProgress(percent=10),
    )

    class Remote:
        async def get(self, owner, job):
            return actual

    class Telegram:
        screens = []

        async def edit(self, owner, message, screen):
            self.screens.append(screen.text)
            return True

    telegram = Telegram()
    progress = ProgressMessages(Remote(), telegram, job_screen, interval=0.02)
    notice = ProgressNotice(owner_id=123, message_id=55, job=actual)
    await progress.update(notice)
    actual.progress.percent = 30
    await progress.update(notice)
    assert len(telegram.screens) == 2 and "۳۰٪" in telegram.screens[-1]


async def test_deferred_progress_reads_completion_again_before_painting():
    actual = JobView(
        id=uuid4(),
        status="downloading",
        status_message_id=55,
        progress=TransferProgress(percent=10),
    )

    class Remote:
        async def get(self, owner, job):
            return actual

    class Telegram:
        screens = []

        async def edit(self, owner, message, screen):
            self.screens.append(screen.text)
            return True

    telegram = Telegram()
    progress = ProgressMessages(Remote(), telegram, job_screen, interval=0.05)
    notice = ProgressNotice(owner_id=123, message_id=55, job=actual)
    await progress.update(notice)
    actual.progress.percent = 30
    pending = asyncio.create_task(progress.update(notice))
    await asyncio.sleep(0.01)
    actual.status = "completed"
    actual.progress.percent = 100
    await pending
    assert "فایل ارسال شد" in telegram.screens[-1]
    assert "۱۰۰٪" in telegram.screens[-1]


async def test_slow_edit_does_not_lock_other_users_cards():
    blocked = asyncio.Event()
    first = JobView(id=uuid4(), status="downloading", status_message_id=55)
    second = JobView(id=uuid4(), status="downloading", status_message_id=56)

    class Remote:
        async def get(self, owner, job):
            return first if owner == 123 else second

    class Telegram:
        async def edit(self, owner, message, screen):
            if owner == 123:
                await blocked.wait()
            return True

    progress = ProgressMessages(Remote(), Telegram(), job_screen)
    pending = asyncio.create_task(
        progress.update(ProgressNotice(owner_id=123, message_id=55, job=first))
    )
    try:
        assert await asyncio.wait_for(
            progress.update(
                ProgressNotice(owner_id=124, message_id=56, job=second)
            ),
            timeout=0.2,
        )
    finally:
        blocked.set()
        await pending
