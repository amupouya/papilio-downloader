import re
from base64 import urlsafe_b64encode

from src.apps.channels.instagram.catalogue.app.interfaces.catalogues import (
    IInstagramCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramHighlights:
    def __init__(self, catalogue: IInstagramCatalogue) -> None:
        self.catalogue = catalogue

    async def highlight(
        self, highlight_id: str, media_id: str | None = None
    ) -> MediaCollection:
        """Resolve the whole highlight or exactly the requested member."""
        if not re.fullmatch(r"[0-9]{1,24}", highlight_id):
            raise MediaSourceError("invalid_source_identity")
        if media_id is None:
            return await self.catalogue.read(
                f"https://www.instagram.com/stories/highlights/{highlight_id}/"
            )
        if not re.fullmatch(r"[0-9]{1,24}", media_id):
            raise MediaSourceError("invalid_source_identity")
        share_id = (
            urlsafe_b64encode(f"highlight:{highlight_id}".encode())
            .decode()
            .rstrip("=")
        )
        media = await self.catalogue.read(
            f"https://www.instagram.com/s/{share_id}?story_media_id={media_id}"
        )
        if len(media.items) != 1:
            raise MediaSourceError("unexpected_highlight_media")
        return media
