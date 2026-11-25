from base64 import urlsafe_b64encode

from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class HighlightsCatalogue:
    def __init__(self, gallery: GalleryCatalogue) -> None:
        self.gallery = gallery

    async def read(
        self, highlight_id: str, media_id: str | None
    ) -> MediaCollection:
        """Extract original highlights from its native provider route."""
        if media_id is None:
            path = f"stories/highlights/{highlight_id}/"
        else:
            share_id = (
                urlsafe_b64encode(f"highlight:{highlight_id}".encode())
                .decode()
                .rstrip("=")
            )
            path = f"s/{share_id}?story_media_id={media_id}"
        media = await self.gallery.read(
            instagram_request(path, subcategory="highlights"),
            media_hosts=INSTAGRAM_MEDIA_HOSTS,
        )
        return media
