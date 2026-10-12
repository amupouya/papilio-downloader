"""Navigation renders native media and preserves durable progress cards."""

from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from downloader_bot.infra.screens import answer_screen, edit_screen
from downloader_bot.presentation import (
    about_screen,
    help_screen,
    history_screen,
    home_screen,
    job_screen,
    new_download_screen,
    usage_screen,
)
from downloader_contracts.api import JobPage, JobView, TransferProgress


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = ""

    def handle_data(self, data):
        self.text += data


def test_photo_screens_fit_native_caption_and_callback_limits():
    screens = [
        home_screen(),
        help_screen(),
        about_screen(),
        new_download_screen(),
        history_screen(JobPage(items=[], offset=0, has_more=False)),
        usage_screen(
            {"limit_bytes": 5_000_000_000, "consumed": 0, "reserved": 0}
        ),
    ]
    for screen in screens:
        visible = VisibleText()
        visible.feed(screen.text)
        assert len(visible.text.encode("utf-16-le")) // 2 <= 1024
        assert screen.artwork is not None
        assert all(
            len(button.action.encode()) <= 64
            for row in screen.buttons
            for button in row
        )


def test_usage_reservations_reduce_remaining_without_becoming_consumption():
    screen = usage_screen(
        {
            "limit_bytes": 5_000_000_000,
            "consumed": 1_000_000_000,
            "reserved": 2_000_000_000,
        }
    )
    assert "<b>۲.۰۰ گیگابایت</b>" in screen.text
    assert "۲۰٪ مصرف‌شده" in screen.text
    assert "۲.۰۰ گیگابایت" in screen.text
    empty = usage_screen({"limit_bytes": 0, "consumed": 0, "reserved": 0})
    assert "سهمیهٔ قابل استفاده تمام شده" in empty.text


def test_collection_progress_is_not_described_as_upload_completion():
    screen = job_screen(
        JobView(
            id=uuid4(),
            status="downloading",
            progress=TransferProgress(
                percent=50,
                basis="items",
                completed_items=5,
                total_items=10,
                title="<track>",
            ),
        )
    )
    assert "۵۰٪" in screen.text and "۵ از ۱۰ فایل آماده" in screen.text
    assert "&lt;track&gt;" in screen.text
    assert "فایل کامل در همین چت است" not in screen.text
    assert screen.artwork is None


async def test_navigation_edits_media_and_detail_edits_caption():
    message = SimpleNamespace(
        photo=[object()],
        edit_media=AsyncMock(),
        edit_caption=AsyncMock(),
        edit_text=AsyncMock(),
    )
    await edit_screen(
        message,
        usage_screen({"limit_bytes": 100, "consumed": 20, "reserved": 0}),
    )
    media = message.edit_media.call_args.args[0]
    assert media.type == "photo" and media.parse_mode == "HTML"
    await edit_screen(
        message, job_screen(JobView(id=uuid4(), status="queued"))
    )
    message.edit_caption.assert_awaited_once()
    message.edit_text.assert_not_awaited()


async def test_new_navigation_sends_photo_and_text_card_stays_text():
    message = SimpleNamespace(
        answer_photo=AsyncMock(),
        answer=AsyncMock(),
        photo=[],
        edit_text=AsyncMock(),
    )
    await answer_screen(message, home_screen())
    message.answer_photo.assert_awaited_once()
    message.answer.assert_not_awaited()
    await edit_screen(
        message, job_screen(JobView(id=uuid4(), status="queued"))
    )
    message.edit_text.assert_awaited_once()


async def test_matching_identity_does_not_repeat_rate_limited_profile_writes():
    from aiogram.types import MenuButtonCommands

    from downloader_bot.infra.branding import (
        COMMANDS,
        DESCRIPTION,
        NAME,
        SHORT_DESCRIPTION,
        BotBranding,
    )

    bot = SimpleNamespace(
        get_my_name=AsyncMock(return_value=SimpleNamespace(name=NAME)),
        get_my_description=AsyncMock(
            return_value=SimpleNamespace(description=DESCRIPTION)
        ),
        get_my_short_description=AsyncMock(
            return_value=SimpleNamespace(short_description=SHORT_DESCRIPTION)
        ),
        get_my_commands=AsyncMock(
            return_value=[
                command.model_copy(update={"is_ephemeral": False})
                for command in COMMANDS
            ]
        ),
        get_chat_menu_button=AsyncMock(return_value=MenuButtonCommands()),
        set_my_name=AsyncMock(
            side_effect=AssertionError("Rate-limited write")
        ),
    )
    await BotBranding(bot).configure()
    bot.set_my_name.assert_not_awaited()
