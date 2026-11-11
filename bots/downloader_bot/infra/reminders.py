import asyncio
import time

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from downloader_bot.config.settings import BotSettings
from downloader_contracts.reminders import (
    MembershipResult,
    ReminderRequest,
    ReminderResult,
)


class ReminderTransport:
    def __init__(self, bot: Bot, settings: BotSettings):
        self.bot, self.settings = bot, settings
        self.admin_checks: dict[str, tuple[float, bool]] = {}
        self.capacity = asyncio.Lock()
        self.membership_capacity = asyncio.Semaphore(8)
        self.admin_check = asyncio.Lock()

    async def membership(self, owner: int, channel: str) -> MembershipResult:
        try:
            async with asyncio.timeout(4):
                async with self.membership_capacity:
                    async with self.admin_check:
                        cached = self.admin_checks.get(channel)
                        if cached is None or cached[0] < time.monotonic():
                            me = await self.bot.get_me(request_timeout=3)
                            access = await self.bot.get_chat_member(
                                channel, me.id, request_timeout=3
                            )
                            admin = access.status in {
                                "administrator",
                                "creator",
                            }
                            if len(self.admin_checks) >= 8:
                                self.admin_checks.clear()
                            self.admin_checks[channel] = (
                                time.monotonic() + (60 if admin else 0),
                                admin,
                            )
                        else:
                            admin = cached[1]
                    if not admin:
                        return MembershipResult(status="unavailable")
                    member = await self.bot.get_chat_member(
                        channel, owner, request_timeout=3
                    )
            if member.status in {"member", "administrator", "creator"} or (
                member.status == "restricted" and member.is_member
            ):
                return MembershipResult(status="member")
            if member.status == "left" or (
                member.status == "restricted" and not member.is_member
            ):
                return MembershipResult(status="nonmember")
            return MembershipResult(status="ineligible")
        except Exception:
            return MembershipResult(status="unavailable")

    async def send(self, request: ReminderRequest) -> ReminderResult:
        async with self.capacity:
            if request.kind == "channel":
                member = await self.membership(
                    request.owner_id, request.channel
                )
                if member.status == "unavailable":
                    return ReminderResult(outcome="retry", retry_after=300)
                if member.status != "nonmember":
                    return ReminderResult(outcome="skipped")
                text = (
                    "🦋 <b>یه دعوت کوچیک برای امشب</b>\n\n"
                    "اگه دوست داری، به کانال عموپویا هم سر "
                    "بزن و همراه‌مون باش 💛\n"
                    "عضویت در این کانال کاملاً اختیاریه."
                )
                action = InlineKeyboardButton(
                    text="✨ دیدن کانال",
                    url="https://t.me/" + request.channel[1:],
                )
            else:
                if not self.settings.stars_enabled:
                    return ReminderResult(outcome="failed")
                text = (
                    "💛 <b>یه یادآوری کوچیک برای حمایت از بات</b>\n\n"
                    "اگه بات برات کاربردیه، حمایت اختیاری تو کمک "
                    "می‌کنه سرور رو ارتقا بدیم "
                    "و دانلودها سریع‌تر و روان‌تر بشن.\n\n"
                    "برای حمایت /support رو بزن. ممنون که همراه مایی 🦋"
                )
                action = InlineKeyboardButton(
                    text="⭐ حمایت اختیاری", callback_data="menu:support"
                )
            markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [action],
                    [
                        InlineKeyboardButton(
                            text="🔕 توقف یادآوری‌ها",
                            callback_data="reminders:off",
                        )
                    ],
                ]
            )
            try:
                message = await self.bot.send_message(
                    request.owner_id,
                    text,
                    parse_mode="HTML",
                    reply_markup=markup,
                    allow_paid_broadcast=False,
                )
                return ReminderResult(
                    outcome="sent", receipt=message.message_id
                )
            except TelegramRetryAfter as error:
                return ReminderResult(
                    outcome="retry",
                    retry_after=min(86400, max(1, error.retry_after)),
                )
            except TelegramForbiddenError:
                return ReminderResult(outcome="failed", blocked=True)
            except TelegramBadRequest:
                return ReminderResult(outcome="failed")
            except Exception:
                return ReminderResult(outcome="unknown")
