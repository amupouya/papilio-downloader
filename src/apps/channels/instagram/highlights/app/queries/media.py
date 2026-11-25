from base64 import urlsafe_b64encode

from src.apps.channels.instagram.catalogue.domain.identities import (
    check_media_id,
)
from src.apps.channels.instagram.catalogue.interfaces import (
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
        check_media_id(highlight_id)
        if media_id is None:
            return await self.catalogue.read(
                f"https://www.instagram.com/stories/highlights/{highlight_id}/"
            )
        check_media_id(media_id)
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
