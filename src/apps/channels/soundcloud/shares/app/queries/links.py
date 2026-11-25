from src.apps.channels.soundcloud.sets.app.interfaces.queries import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.shares.app.interfaces.links import (
    ISoundCloudShareLinks,
)
from src.apps.channels.soundcloud.shares.domain.targets import (
    check_share_code,
    share_target,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
)
from src.shared.media.results import MediaCollection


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

    async def short_link(self, code: str) -> MediaCollection:
        """Resolve a SoundCloud share to its canonical track or set."""
        check_share_code(code)
        target = await self.links.resolve(code)
        if share_target(target) == "set":
            result = await self.sets.from_url(target)
        else:
            result = await self.tracks.from_url(target)
        return result
