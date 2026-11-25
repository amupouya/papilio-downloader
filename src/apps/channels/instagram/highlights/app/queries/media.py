import re

from src.apps.channels.instagram.highlights.app.interfaces.catalogues import (
    IHighlightsCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramHighlights:
    def __init__(self, catalogue: IHighlightsCatalogue) -> None:
        self.catalogue = catalogue

    async def highlight(
        self, highlight_id: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve the whole highlight or exactly the requested member."""
        if not re.fullmatch(r"[0-9]{1,24}", highlight_id) or (
            media_id is not None and not re.fullmatch(r"[0-9]{1,24}", media_id)
        ):
            raise MediaSourceError("invalid_source_identity")
        media = await self.catalogue.read(highlight_id, media_id)
        if media_id is not None and len(media.items) != 1:
            raise MediaSourceError("unexpected_highlight_media")
        return media
