from src.apps.telegram_ui.interaction.domain.search import (
    SearchResult,
    SearchSource,
    SearchUnavailable,
)


class DisabledTelegramSearch:
    async def find(
        self, source: SearchSource, text: str
    ) -> tuple[SearchResult, ...]:
        """Keep the Telegram conversation available without Channels."""
        raise SearchUnavailable
