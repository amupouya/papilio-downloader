from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class XPostCatalogue:
    def __init__(self, catalogue: GalleryCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str) -> MediaCollection:
        """Resolve this provider's ordered media through gallery-dl."""
        request = GalleryRequest(
            url=url,
            category="twitter",
            subcategories=("tweet",),
            hosts=("x.com", "twitter.com", "twimg.com"),
        )
        return await self.catalogue.read(request, media_hosts=("twimg.com",))
