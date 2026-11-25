from src.apps.channels.soundcloud.tracks.app.interfaces.catalogues import (
    ISoundCloudCatalogue,
)
from src.apps.channels.soundcloud.tracks.domain.identities import check_slug
from src.shared.media.results import MediaCollection


class SoundCloudSets:
    def __init__(self, catalogue: ISoundCloudCatalogue) -> None:
        self.catalogue = catalogue

    async def collection(self, artist: str, slug: str) -> MediaCollection:
        """Read every member in a supported SoundCloud set."""
        check_slug(artist)
        check_slug(slug)
        collection = await self.catalogue.collection(
            f"https://soundcloud.com/{artist}/sets/{slug}"
        )
        return collection
