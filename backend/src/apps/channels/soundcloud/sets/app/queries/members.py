from dataclasses import replace

from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.sets.domain.identities import (
    check_set_identity,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class SoundCloudSets:
    def __init__(
        self, catalogue: ISoundCloudSetCatalogue, tracks: ISoundCloudTracks
    ) -> None:
        self.catalogue = catalogue
        self.tracks = tracks

    async def collection(self, artist: str, slug: str) -> MediaCollection:
        """Read every member in a supported SoundCloud set."""
        check_set_identity(artist, slug)
        collection = await self.from_url(
            f"https://soundcloud.com/{artist}/sets/{slug}"
        )
        return collection

    async def from_url(self, url: str) -> MediaCollection:
        """Read the complete audio from a resolved provider URL."""
        catalogue = await self.catalogue.collection(url)
        items = []
        for member in catalogue.members:
            selected = await self.tracks.from_url(member.url)
            asset = selected.items[0]
            if asset.metadata.source_id != member.id:
                raise MediaSourceError("soundcloud_set_identity_mismatch")
            facts = replace(
                asset.metadata, album=asset.metadata.album or catalogue.title
            )
            items.append(replace(asset, metadata=facts))
        return MediaCollection(tuple(items))
