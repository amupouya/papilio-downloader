from urllib.parse import urlsplit

from src.shared.infra.http.links import PublicLinkExpander
from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class SoundCloudCatalogue:
    def __init__(
        self, catalogue: NativeCatalogue, links: PublicLinkExpander
    ) -> None:
        self.catalogue = catalogue
        self.links = links

    async def read(self, url: str, *, extractor: str) -> MediaCollection:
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

    async def read_short(self, url: str) -> MediaCollection:
        target = await self.links.expand(
            url,
            aliases=("on.soundcloud.com",),
            destinations=(
                "soundcloud.com",
                "www.soundcloud.com",
                "m.soundcloud.com",
            ),
        )
        parts = urlsplit(target).path.strip("/").split("/")
        if len(parts) == 3 and parts[1] == "sets":
            return await self.read(target, extractor="SoundcloudSet")
        if len(parts) == 2:
            return await self.read(target, extractor="Soundcloud")
        raise MediaSourceError("invalid_source_destination")
