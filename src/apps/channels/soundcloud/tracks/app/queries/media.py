from src.apps.channels.soundcloud.tracks.app.interfaces.catalogues import (
    ISoundCloudCatalogue,
)
from src.apps.channels.soundcloud.tracks.domain.identities import check_slug
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class SoundCloudTracks:
    def __init__(self, catalogue: ISoundCloudCatalogue) -> None:
        self.catalogue = catalogue

    async def track(self, artist: str, slug: str) -> MediaCollection:
        """Read a complete public SoundCloud track."""
        check_slug(artist)
        check_slug(slug)
        result = await self.from_url(f"https://soundcloud.com/{artist}/{slug}")
        return result

    async def from_url(self, url: str) -> MediaCollection:
        """Read the complete audio from a resolved provider URL."""
        result = await self.catalogue.track(url)
        if (
            len(result.items) != 1
            or result.items[0].kind is not MediaKind.AUDIO
        ):
            raise MediaSourceError("unexpected_soundcloud_media")
        return result
