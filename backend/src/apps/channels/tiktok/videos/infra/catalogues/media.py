from src.apps.channels.tiktok.videos.infra.http.resolver import TikTokResolver
from src.shared.infra.gallerydl.tiktok import TikTokGallery
from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class TikTokCatalogue:
    def __init__(
        self,
        catalogue: NativeCatalogue,
        resolver: TikTokResolver,
        gallery: TikTokGallery,
    ) -> None:
        self.catalogue = catalogue
        self.resolver = resolver
        self.gallery = gallery

    async def read(self, url: str, *, extractor: str) -> MediaCollection:
        """Resolve a complete source through the bounded native engine."""
        try:
            result = await self.resolver.read(url, hosts=self.gallery.hosts)
        except MediaSourceError as error:
            if str(error) != "tiktok_resolver_unavailable":
                raise
            result = None
        if result is None:
            request = ExtractionRequest(
                url=url,
                extractor=extractor,
                hosts=self.gallery.hosts,
                format="best[protocol=https]/best[protocol^=m3u8]",
                max_entries=1,
            )
            try:
                result = await self.catalogue.read(
                    request, media_hosts=self.gallery.hosts
                )
            except MediaSourceError as error:
                if str(error) != "no_selected_format":
                    raise
                result = await self.gallery.read(url)
        return result
