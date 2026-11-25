from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.results import MediaCollection


class SoundCloudCatalogue:
    def __init__(self, catalogue: NativeCatalogue) -> None:
        self.catalogue = catalogue

    async def track(self, url: str) -> MediaCollection:
        """Select complete audio from a canonical track URL."""
        result = await self._read(url, extractor="Soundcloud")
        return result

    async def collection(self, url: str) -> MediaCollection:
        """Select all complete audio members of a canonical set URL."""
        result = await self._read(url, extractor="SoundcloudSet")
        return result

    async def _read(self, url: str, *, extractor: str) -> MediaCollection:
        """Resolve a complete source through the bounded native engine."""
        request = ExtractionRequest(
            url=url,
            extractor=extractor,
            hosts=("soundcloud.com", "sndcdn.com"),
            format=(
                "bestaudio[format_id!*=preview][protocol^=http][url^=https]/"
                "bestaudio[format_id!*=preview][protocol^=m3u8]"
            ),
            max_entries=100,
        )
        return await self.catalogue.read(
            request, media_hosts=("soundcloud.com", "sndcdn.com")
        )
