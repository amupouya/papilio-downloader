from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.buttons.app.interfaces.records import ITelegramButtons
from src.apps.telegram.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.content.app.interfaces.records import ITelegramContent
from src.apps.telegram.settings.app.interfaces.records import ITelegramSettings
from src.apps.telegram_ui.interaction.domain.home import Home


class TelegramHome:
    def __init__(
        self,
        settings: ITelegramSettings,
        content: ITelegramContent,
        buttons: ITelegramButtons,
    ) -> None:
        self.settings = settings
        self.content = content
        self.buttons = buttons

    @transactional
    async def read(self, bot_id: int) -> Home:
        """Materialize the selected bot's visual settings before network I/O.

        Args:
            bot_id: Authenticated and registered bot.
        Returns:
            Bot-specific content with defaults for absent settings.
        """
        settings = await self.settings.find_current(bot_id)
        content = await self.content.find_current(bot_id)
        button = await self.buttons.find_appearance(bot_id, "search")
        return Home(
            settings.name if settings else "Papilio Downloader",
            settings.description if settings else None,
            content.texts.get("welcome") if content else None,
            content.texts.get("help") if content else None,
            content.images.get("welcome") if content else None,
            settings.mini_app_url if settings else None,
            button or TelegramButtonAppearance(),
        )
