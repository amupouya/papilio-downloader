from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class PinterestPinCatalogue:
    def __init__(self, catalogue: GalleryCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str) -> MediaCollection:
        """Resolve this provider's ordered media through gallery-dl."""
        request = GalleryRequest(
            url=url,
            category="pinterest",
            subcategories=("pin", "pinit"),
            hosts=("pinterest.com", "pin.it", "pinimg.com"),
        )
        result = await self.catalogue.read(
            request, media_hosts=("pinimg.com",)
        )
        return result
