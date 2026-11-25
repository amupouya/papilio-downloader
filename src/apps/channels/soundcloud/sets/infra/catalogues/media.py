from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.soundcloud import (
    SOUNDCLOUD_HOSTS,
    soundcloud_request,
)
from src.shared.media.results import MediaCollection


class SoundCloudSetCatalogue:
    def __init__(self, catalogue: NativeCatalogue) -> None:
        self.catalogue = catalogue

    async def collection(self, url: str) -> MediaCollection:
        """Read original audio through the bounded SoundCloud extractor."""
        result = await self.catalogue.read(
            soundcloud_request(url, extractor="SoundcloudSet"),
            media_hosts=SOUNDCLOUD_HOSTS,
        )
        return result
