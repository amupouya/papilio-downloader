from asyncio import create_task, gather
from collections.abc import AsyncGenerator
from dataclasses import replace
from itertools import batched

from src.apps.channels.soundcloud.sets.app.interfaces.catalogues import (
    ISoundCloudSetCatalogue,
)
from src.apps.channels.soundcloud.sets.domain.identities import (
    check_set_identity,
)
from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudMember,
    SoundCloudRecording,
    SoundCloudUnavailable,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.reads import (
    ISoundCloudTracks,
)
from src.shared.media.errors import MediaSourceError


class SoundCloudSets:
    read_ahead = 2

    def __init__(
        self, catalogue: ISoundCloudSetCatalogue, tracks: ISoundCloudTracks
    ) -> None:
        self.catalogue = catalogue
        self.tracks = tracks

    def collection(
        self, artist: str, slug: str
    ) -> AsyncGenerator[SoundCloudRecording]:
        """Open the ordered member stream for one public set."""
        check_set_identity(artist, slug)
        return self.from_url(f"https://soundcloud.com/{artist}/sets/{slug}")

    async def from_url(self, url: str) -> AsyncGenerator[SoundCloudRecording]:
        """Yield each complete recording after validating the set's order."""
        catalogue = await self.catalogue.collection(url)
        for batch in batched(catalogue.members, self.read_ahead):
            tasks = [
                create_task(self._recording(member, catalogue.title))
                for member in batch
            ]
            try:
                for task in tasks:
                    yield await task
            finally:
                for task in tasks:
                    task.cancel()
                await gather(*tasks, return_exceptions=True)

    async def _recording(
        self, member: SoundCloudMember, title: str
    ) -> SoundCloudRecording:
        if member.restricted:
            result: SoundCloudRecording = SoundCloudUnavailable(
                "soundcloud_track_restricted"
            )
        else:
            try:
                selected = await self.tracks.from_url(member.url)
            except MediaSourceError as error:
                result = SoundCloudUnavailable(str(error))
            else:
                asset = selected.items[0]
                if asset.metadata.source_id != member.id:
                    result = SoundCloudUnavailable(
                        "soundcloud_set_identity_mismatch"
                    )
                else:
                    facts = replace(
                        asset.metadata, album=asset.metadata.album or title
                    )
                    result = replace(asset, metadata=facts)
        return result
