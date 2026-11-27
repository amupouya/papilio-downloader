from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.buttons.app.interfaces.records import ITelegramButtons
from src.apps.telegram.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.content.app.interfaces.records import ITelegramContent
from src.apps.telegram.content.domain.dtos.images import TelegramImageReference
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
        texts = content.texts if content else {}
        welcome = texts.get("welcome_markdown")
        help_text = texts.get("help_markdown")
        cover = content.images.get("welcome") if content else None
        upload = TelegramImageReference.parse(cover) if cover else None
        return Home(
            settings.name if settings else "Papilio Downloader",
            settings.description if settings else None,
            welcome if welcome is not None else texts.get("welcome"),
            help_text if help_text is not None else texts.get("help"),
            cover if upload is None else None,
            settings.mini_app_url if settings else None,
            button or TelegramButtonAppearance(),
            welcome_markdown=welcome is not None,
            help_markdown=help_text is not None,
            cover_file_id=upload.file_id
            if upload is not None and upload.bot_id == bot_id
            else None,
        )
