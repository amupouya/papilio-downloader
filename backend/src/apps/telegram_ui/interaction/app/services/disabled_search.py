from src.apps.telegram_ui.interaction.domain.enums.search import (
    SearchFailure,
    SearchSource,
)


class DisabledTelegramSearch:
    async def find(self, source: SearchSource, text: str) -> SearchFailure:
        """Keep the Telegram conversation available without Channels."""
        return SearchFailure.DISABLED
