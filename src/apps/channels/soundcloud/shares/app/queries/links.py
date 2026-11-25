import re
from urllib.parse import urlsplit

from src.apps.channels.soundcloud.tracks.app.interfaces.catalogues import (
    ISoundCloudCatalogue,
)
from src.shared.http.interfaces.links import IPublicLinkExpander
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class SoundCloudShares:
    def __init__(
        self, links: IPublicLinkExpander, catalogue: ISoundCloudCatalogue
    ) -> None:
        self.links = links
        self.catalogue = catalogue

    async def short_link(self, code: str) -> MediaCollection:
        """Resolve a SoundCloud share to its canonical track or set."""
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", code):
            raise MediaSourceError("invalid_source_identity")
        target = await self.links.expand(
            f"https://on.soundcloud.com/{code}",
            aliases=("on.soundcloud.com",),
            destinations=(
                "soundcloud.com",
                "www.soundcloud.com",
                "m.soundcloud.com",
            ),
        )
        parts = urlsplit(target).path.strip("/").split("/")
        if len(parts) == 3 and parts[1] == "sets":
            result = await self.catalogue.collection(target)
        elif len(parts) == 2:
            result = await self.catalogue.track(target)
        else:
            raise MediaSourceError("invalid_source_destination")
        return result
