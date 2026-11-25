import re
from urllib.parse import urlsplit

from src.apps.channels.soundcloud.sets.app.interfaces.queries import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.shares.app.interfaces.links import (
    ISoundCloudShareLinks,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
)
from src.shared.media.errors import MediaSourceError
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
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", code):
            raise MediaSourceError("invalid_source_identity")
        target = await self.links.resolve(code)
        parts = urlsplit(target).path.strip("/").split("/")
        if len(parts) == 3 and parts[1] == "sets":
            result = await self.sets.from_url(target)
        elif len(parts) == 2:
            result = await self.tracks.from_url(target)
        else:
            raise MediaSourceError("invalid_source_destination")
        return result
