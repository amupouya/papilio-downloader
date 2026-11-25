from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.results import MediaCollection


class TikTokCatalogue:
    def __init__(self, catalogue: NativeCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str, *, extractor: str) -> MediaCollection:
        """Resolve a complete source through the bounded native engine."""
        request = ExtractionRequest(
            url=url,
            extractor=extractor,
            hosts=(
                "tiktok.com",
                "tiktokv.com",
                "tiktokcdn.com",
                "tiktokcdn-us.com",
                "byteoversea.com",
                "ibytedtos.com",
            ),
            format="best[protocol=https]/best[protocol^=m3u8]",
            max_entries=1,
        )
        return await self.catalogue.read(
            request,
            media_hosts=(
                "tiktok.com",
                "tiktokv.com",
                "tiktokcdn.com",
                "tiktokcdn-us.com",
                "byteoversea.com",
                "ibytedtos.com",
            ),
        )
