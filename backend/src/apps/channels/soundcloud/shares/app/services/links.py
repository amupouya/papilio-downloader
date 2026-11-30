from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.channels.soundcloud.sets.app.interfaces.reads import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudRecording,
)
from src.apps.channels.soundcloud.shares.app.interfaces.links import (
    ISoundCloudShareLinks,
)
from src.apps.channels.soundcloud.shares.domain.targets import (
    check_share_code,
    share_target,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.reads import (
    ISoundCloudTracks,
)


class SoundCloudShares:
    def __init__(
        self,
        links: ISoundCloudShareLinks,
        tracks: ISoundCloudTracks,
        sets: ISoundCloudSets,
    ) -> None:
        self.links = links
        self.tracks = tracks
        self.sets = sets

    async def short_link(
        self, code: str
    ) -> AsyncGenerator[SoundCloudRecording]:
        """Resolve a SoundCloud share to its canonical track or set."""
        check_share_code(code)
        target = await self.links.resolve(code)
        if share_target(target) == "set":
            async with aclosing(self.sets.from_url(target)) as items:
                async for item in items:
                    yield item
        else:
            result = await self.tracks.from_url(target)
            yield result.items[0]
