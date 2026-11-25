from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.sets.domain.identities import (
    check_set_identity,
)
from src.shared.media.results import MediaCollection


class SoundCloudSets:
    def __init__(self, catalogue: ISoundCloudSetCatalogue) -> None:
        self.catalogue = catalogue

    async def collection(self, artist: str, slug: str) -> MediaCollection:
        """Read every member in a supported SoundCloud set."""
        check_set_identity(artist, slug)
        collection = await self.from_url(
            f"https://soundcloud.com/{artist}/sets/{slug}"
        )
        return collection

    async def from_url(self, url: str) -> MediaCollection:
        """Read the complete audio from a resolved provider URL."""
        collection = await self.catalogue.collection(url)
        return collection
