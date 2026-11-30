from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtons,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContentQuery,
)
from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettings,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.home import Home


class TelegramHome:
    def __init__(
        self,
        settings: ITelegramSettings,
        content: ITelegramContentQuery,
        buttons: ITelegramButtons,
        bots: ITelegramBots,
    ) -> None:
        self.settings = settings
        self.content = content
        self.buttons = buttons
        self.bots = bots

    async def appearance(self, bot_id: int) -> BotAppearance:
        """Read the bot's presentation preferences without its profile."""
        content = await self.content.find_current(bot_id)
        buttons = await self.buttons.appearances(bot_id)
        return BotAppearance(
            buttons,
            content.texts if content else {},
            content.images if content else {},
        )

    async def read(self, bot_id: int) -> Home:
        """Materialize the selected bot's visual settings before network I/O.

        Args:
            bot_id: Authenticated and registered bot.
        Returns:
            Bot-specific content with defaults for absent settings.
        """
        settings = await self.settings.find_current(bot_id)
        account = await self.bots.get(bot_id)
        appearance = await self.appearance(bot_id)
        texts = appearance.texts
        welcome = texts.get("welcome_markdown")
        help_text = texts.get("help_markdown")
        cover = appearance.images.get("welcome")
        return Home(
            settings.name if settings else account.name,
            settings.description if settings else None,
            welcome if welcome is not None else texts.get("welcome"),
            help_text if help_text is not None else texts.get("help"),
            cover,
            settings.mini_app_url if settings else None,
            appearance,
            welcome_markdown=welcome is not None,
            help_markdown=help_text is not None,
            inline_queries=account.inline_queries,
        )
