from collections.abc import Callable

from downloader_bot.interfaces import TelegramMessages
from downloader_contracts.api import Notice


class UserNotices:
    def __init__(
        self, telegram: TelegramMessages, render: Callable[[str], str]
    ):
        self.telegram = telegram
        self.render = render

    async def notice(self, request: Notice) -> bool:
        text = self.render(request.error)
        notified = await self.telegram.notify(request.owner_id, text)
        return notified
