from hashlib import sha256
from html import escape

from aiogram.enums import ParseMode
from aiogram.types import (
    InlineQueryResultArticle,
    InputTextMessageContent,
    LinkPreviewOptions,
)

from src.apps.telegram_ui.interaction.domain.models.search import SearchResult


class InlineSearchResults:
    @staticmethod
    def article(
        hit: SearchResult, index: int, platform: str, link_title: str
    ) -> InlineQueryResultArticle:
        """Render the native Telegram result and the message it shares.

        Args:
            hit: Public result metadata from the selected platform.
            index: Position in the inline results.
            platform: Display name of the search platform.
            link_title: Localized label for the original link.
        Returns:
            A text result with its own cover and available metadata.
        """
        title = hit.title[:120]
        byline = hit.artist or hit.creator
        facts = [byline[:80]] if byline else []
        if hit.duration_seconds is not None and hit.duration_seconds >= 0:
            minutes, seconds = divmod(int(hit.duration_seconds), 60)
            facts.append(f"{minutes}:{seconds:02d}")
        facts.append(platform)
        description = " · ".join(facts)

        cover = hit.thumbnail_url
        preview = LinkPreviewOptions(is_disabled=True)
        if cover:
            preview = LinkPreviewOptions(
                url=cover, prefer_large_media=True, show_above_text=True
            )
        return InlineQueryResultArticle(
            id=sha256(f"{index}:{hit.url}".encode()).hexdigest(),
            title=title,
            description=description,
            thumbnail_url=cover,
            input_message_content=InputTextMessageContent(
                message_text=(
                    f"<b>{escape(title)}</b>\n"
                    f"{escape(description)}\n"
                    f'<a href="{escape(hit.url, quote=True)}">'
                    f"{escape(link_title[:160])}</a>"
                ),
                parse_mode=ParseMode.HTML,
                link_preview_options=preview,
            ),
        )
