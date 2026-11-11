from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.infra.screens import answer_screen
from downloader_bot.interfaces import IMembershipChecks
from downloader_bot.presentation import error_screen


class MembershipUpdates:
    def __init__(self, checks: IMembershipChecks):
        self.checks = checks
        self.router = Router(name="download-membership")
        self.router.callback_query.register(
            self.check, F.data == "membership:check"
        )

    async def check(self, callback: CallbackQuery) -> None:
        await callback.answer()
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.type != "private"
            or message.chat.id != callback.from_user.id
        ):
            return
        try:
            result = await self.checks.download_access(callback.from_user.id)
        except DownloadRequestFailed:
            await answer_screen(
                message, error_screen("membership_unavailable")
            )
            return
        if result.status in {"member", "not_required"}:
            await message.answer(
                "✅ عضویت تأیید شد. لینک دانلودت را دوباره بفرست 🦋"
                if result.status == "member"
                else "دانلود فعال است؛ لینک دانلودت را بفرست 🦋"
            )
            return
        await answer_screen(
            message,
            error_screen(
                "membership_unavailable"
                if result.status == "unavailable"
                else "membership_required"
            ),
        )
