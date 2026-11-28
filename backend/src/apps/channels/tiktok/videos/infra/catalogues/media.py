from src.apps.channels.tiktok.videos.infra.http.playback import TikTokPlayback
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
        playback: TikTokPlayback,
        gallery: TikTokGallery,
    ) -> None:
        self.catalogue = catalogue
        self.resolver = resolver
        self.playback = playback
        self.gallery = gallery

    async def read(
        self, url: str, *, extractor: str, max_height: int | None = None
    ) -> MediaCollection:
        """Resolve through the configured resolver, player or extractor.

        Args:
            url: Public TikTok video or short link.
            extractor: Native extractor for the input link form.
            max_height: Optional native rendition ceiling.
        Returns:
            The selected source and its public metadata.
        Raises:
            MediaSourceError: No usable source or a rejected resolver response.
        """
        result = (
            await self.playback.read(url, max_height=max_height)
            if max_height
            else None
        )
        if result is None:
            try:
                result = await self.resolver.read(
                    url, hosts=self.gallery.hosts
                )
            except MediaSourceError as error:
                if str(error) != "tiktok_resolver_unavailable":
                    raise
                result = None
        if result is None and max_height is None:
            result = await self.playback.read(url)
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
