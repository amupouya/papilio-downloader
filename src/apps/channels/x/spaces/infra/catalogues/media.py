from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.results import MediaCollection


class SpaceCatalogue:
    def __init__(self, catalogue: NativeCatalogue) -> None:
        self.catalogue = catalogue

    async def read(self, url: str, *, extractor: str) -> MediaCollection:
        """Resolve a complete source through the bounded native engine."""
        request = ExtractionRequest(
            url=url,
            extractor=extractor,
            hosts=("x.com", "twitter.com", "twimg.com", "pscp.tv"),
            format=(
                "best[protocol=https]/best[protocol^=m3u8]/"
                "bestaudio[protocol=https]/bestaudio[protocol^=m3u8]"
            ),
            max_entries=1,
        )
        result = await self.catalogue.read(
            request, media_hosts=("twimg.com", "pscp.tv")
        )
        return result
