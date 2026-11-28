from yarl import URL

from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class TikTokGallery:
    hosts = (
        "tiktok.com",
        "tiktokv.com",
        "tiktokcdn.com",
        "tiktokcdn-us.com",
        "tiktokcdn-eu.com",
        "byteoversea.com",
        "ibytedtos.com",
    )

    def __init__(self, catalogue: GalleryCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str) -> MediaCollection:
        """Read the public post and its original media in source order.

        Args:
            url: An admitted post or TikTok share URL.
        Returns:
            The complete set of disclosed original media URLs.
        """
        address = URL(url)
        if address.host == "m.tiktok.com":
            address = address.with_host("www.tiktok.com")
        request = GalleryRequest(
            url=str(address),
            category="tiktok",
            subcategories=("post", "vmpost"),
            hosts=self.hosts,
        )
        result = await self.catalogue.read(request, media_hosts=self.hosts)
        return result
