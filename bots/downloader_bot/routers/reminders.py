from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from downloader_bot.app.reminders import IReminderRequests
from downloader_bot.domain.errors import DownloadRequestFailed


class ReminderUpdates:
    def __init__(self, requests: IReminderRequests):
        self.requests = requests
        self.router = Router(name="optional reminders")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.off, Command("reminders_off"))
        self.router.message.register(self.on, Command("reminders_on"))
        self.router.callback_query.register(
            self.stop, F.data == "reminders:off"
        )

    async def off(self, message: Message):
        if not message.from_user:
            return
        await self.change(message, message.from_user.id, False)

    async def on(self, message: Message):
        if not message.from_user:
            return
        await self.change(message, message.from_user.id, True)

    async def change(self, message: Message, owner: int, enabled: bool):
        try:
            await self.requests.reminder_preference(owner, enabled)
            text = (
                "🦋 یادآوری‌ها فعال شدند. هر وقت خواستی با "
                "/reminders_off خاموش‌شون کن."
                if enabled
                else (
                    "🔕 دعوت کانال و یادآوری حمایت خاموش شدند. "
                    "دانلودها مثل قبل در دسترست هستن.\n"
                    "فعال‌سازی دوباره: /reminders_on"
                )
            )
        except DownloadRequestFailed:
            text = "تغییر ذخیره نشد؛ لطفاً کمی بعد دوباره امتحان کن."
        await message.answer(text)

    async def stop(self, callback: CallbackQuery):
        await callback.answer()
        if (
            isinstance(callback.message, Message)
            and callback.message.chat.id == callback.from_user.id
        ):
            await self.change(callback.message, callback.from_user.id, False)
