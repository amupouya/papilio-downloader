from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonQuery,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContentQuery,
)
from src.apps.telegram.appearance.content.domain.locales import (
    TelegramLocale,
    localized_copy,
)
from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingsQuery,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.home import Home


class TelegramHome:
    def __init__(
        self,
        settings: ITelegramSettingsQuery,
        content: ITelegramContentQuery,
        buttons: ITelegramButtonQuery,
        bots: ITelegramBots,
    ) -> None:
        self.settings = settings
        self.content = content
        self.buttons = buttons
        self.bots = bots

    async def appearance(
        self, bot_id: int, language_code: str | None = None
    ) -> BotAppearance:
        """Read the bot's presentation preferences without its profile."""
        content = await self.content.find_current(bot_id)
        overrides = await self.buttons.appearances(bot_id)
        defaults = content.buttons if content else {}
        locale = TelegramLocale.choose(language_code)
        texts = localized_copy(content.texts if content else {}, locale)
        return BotAppearance(
            {
                key: TelegramButtonAppearance.effective(
                    defaults.get(key), overrides.get(key)
                )
                for key in ButtonKey
            },
            texts,
            content.images if content else {},
            locale,
        )

    async def read(
        self, bot_id: int, language_code: str | None = None
    ) -> Home:
        """Materialize the selected bot's visual settings before network I/O.

        Args:
            bot_id: Authenticated and registered bot.
            language_code: Telegram client language tag, if provided.
        Returns:
            Bot-specific content with defaults for absent settings.
        """
        settings = await self.settings.find_current(bot_id)
        account = await self.bots.get(bot_id)
        appearance = await self.appearance(bot_id, language_code)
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
