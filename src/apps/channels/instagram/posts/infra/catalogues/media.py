from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class PostsCatalogue:
    def __init__(self, gallery: GalleryCatalogue) -> None:
        self.gallery = gallery

    async def read(self, path: str, code: str) -> MediaCollection:
        """Extract original posts from its native provider route."""
        path = f"{path}/{code}/"
        media = await self.gallery.read(
            instagram_request(path, subcategory="post"),
            media_hosts=INSTAGRAM_MEDIA_HOSTS,
        )
        return media
