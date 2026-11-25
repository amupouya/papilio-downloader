from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class StoriesCatalogue:
    def __init__(self, gallery: GalleryCatalogue) -> None:
        self.gallery = gallery

    async def read(
        self, username: str, media_id: str | None
    ) -> MediaCollection:
        """Extract original stories from its native provider route."""
        path = f"stories/{username}/"
        if media_id is not None:
            path += f"{media_id}/"
        media = await self.gallery.read(
            instagram_request(path, subcategory="stories"),
            media_hosts=INSTAGRAM_MEDIA_HOSTS,
        )
        return media
