from src.apps.channels.instagram.highlights.app.interfaces.catalogues import (
    IHighlightsCatalogue,
)
from src.apps.channels.instagram.highlights.domain.selection import (
    check_highlight_identity,
    check_selected_media,
)
from src.shared.media.results import MediaCollection


class InstagramHighlights:
    def __init__(self, catalogue: IHighlightsCatalogue) -> None:
        self.catalogue = catalogue

    async def highlight(
        self, highlight_id: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve the whole highlight or exactly the requested member."""
        check_highlight_identity(highlight_id, media_id)
        media = await self.catalogue.read(highlight_id, media_id)
        check_selected_media(media, media_id)
        return media
