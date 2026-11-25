from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class InstagramCatalogue:
    def __init__(self, catalogue: GalleryCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str) -> MediaCollection:
        """Resolve this provider's ordered media through gallery-dl."""
        request = GalleryRequest(
            url=url,
            category="instagram",
            subcategories=("post", "reel", "stories", "highlights"),
            hosts=("instagram.com", "cdninstagram.com", "fbcdn.net"),
        )
        return await self.catalogue.read(
            request,
            media_hosts=("cdninstagram.com", "fbcdn.net", "instagram.com"),
        )
