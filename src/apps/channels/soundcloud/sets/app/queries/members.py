from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.tracks.domain.identities import check_slug
from src.shared.media.results import MediaCollection


class SoundCloudSets:
    def __init__(self, catalogue: ISoundCloudSetCatalogue) -> None:
        self.catalogue = catalogue

    async def collection(self, artist: str, slug: str) -> MediaCollection:
        """Read every member in a supported SoundCloud set."""
        check_slug(artist)
        check_slug(slug)
        collection = await self.from_url(
            f"https://soundcloud.com/{artist}/sets/{slug}"
        )
        return collection

    async def from_url(self, url: str) -> MediaCollection:
        """Read the complete audio from a resolved provider URL."""
        collection = await self.catalogue.collection(url)
        return collection
