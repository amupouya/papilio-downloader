from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.settings.app.interfaces.settings import (
    IUserSettingsReaderService,
)
from src.apps.telegram.appearance.buttons.app.helper.appearance import (
    ButtonPresentation,
)
from src.apps.telegram.appearance.buttons.app.interfaces.buttons import (
    ITelegramButtonReaderService,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.content.app.interfaces.content import (
    ITelegramContentReaderService,
)
from src.apps.telegram.appearance.content.domain.locales import localized_copy
from src.apps.telegram.appearance.settings.app.interfaces.settings import (
    ITelegramSettingsReaderService,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.domain.models.home import Home
from src.shared.enums.locales import TelegramLocale


class TelegramHome:
    def __init__(
        self,
        settings: ITelegramSettingsReaderService,
        content: ITelegramContentReaderService,
        buttons: ITelegramButtonReaderService,
        bots: ITelegramBots,
        profiles: IUserProfiles,
        user_settings: IUserSettingsReaderService,
    ) -> None:
        self.settings = settings
        self.content = content
        self.buttons = buttons
        self.bots = bots
        self.profiles = profiles
        self.user_settings = user_settings

    async def appearance(
        self,
        bot_id: int,
        language_code: str | None = None,
        *,
        telegram_user_id: int | None = None,
    ) -> BotAppearance:
        """Read the bot's presentation preferences without its profile."""
        account = await self.bots.get(bot_id)
        result = await self._appearance(
            bot_id, language_code, telegram_user_id, account.inline_queries
        )
        return result

    async def _appearance(
        self,
        bot_id: int,
        language_code: str | None,
        telegram_user_id: int | None,
        inline_queries: bool,
    ) -> BotAppearance:
        content = await self.content.find_current(bot_id)
        overrides = await self.buttons.appearances(bot_id)
        defaults = content.buttons if content else {}
        locale = TelegramLocale.choose(language_code)
        if telegram_user_id is not None:
            profile = await self.profiles.find_by_telegram_id(telegram_user_id)
            if profile is not None:
                selected = await self.user_settings.read(profile.id)
                locale = selected.language or locale
        texts = localized_copy(content.texts if content else {}, locale)
        return BotAppearance(
            {
                key: ButtonPresentation.effective(
                    defaults.get(key), overrides.get(key)
                )
                for key in ButtonKey
            },
            texts,
            content.images if content else {},
            locale,
            inline_queries,
        )

    async def read(
        self,
        bot_id: int,
        language_code: str | None = None,
        *,
        telegram_user_id: int | None = None,
    ) -> Home:
        """Materialize the selected bot's visual settings before network I/O.

        Args:
            bot_id: Authenticated and registered bot.
            language_code: Telegram client language tag, if provided.
            telegram_user_id: Viewer whose saved language has priority.
        Returns:
            Bot-specific content with defaults for absent settings.
        """
        settings = await self.settings.find_current(bot_id)
        account = await self.bots.get(bot_id)
        appearance = await self._appearance(
            bot_id, language_code, telegram_user_id, account.inline_queries
        )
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
            bot_username=account.username,
        )
