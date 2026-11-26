from src.apps.channels.tiktok.videos.infra.http.resolver import TikTokResolver
from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class TikTokCatalogue:
    _hosts = (
        "tiktok.com",
        "tiktokv.com",
        "tiktokcdn.com",
        "tiktokcdn-us.com",
        "byteoversea.com",
        "ibytedtos.com",
    )

    def __init__(
        self, catalogue: NativeCatalogue, resolver: TikTokResolver
    ) -> None:
        self.catalogue = catalogue
        self.resolver = resolver

    async def read(self, url: str, *, extractor: str) -> MediaCollection:
        """Resolve a complete source through the bounded native engine."""
        try:
            result = await self.resolver.read(url, hosts=self._hosts)
        except MediaSourceError as error:
            if str(error) != "tiktok_resolver_unavailable":
                raise
            result = None
        if result is None:
            request = ExtractionRequest(
                url=url,
                extractor=extractor,
                hosts=self._hosts,
                format="best[protocol=https]/best[protocol^=m3u8]",
                max_entries=1,
            )
            result = await self.catalogue.read(
                request, media_hosts=self._hosts
            )
        return result
