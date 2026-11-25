import re

from src.apps.channels.soundcloud.tracks.app.interfaces.catalogues import (
    ISoundCloudCatalogue,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def _check(value: str, pattern: str) -> None:
    if re.fullmatch(pattern, value) is None:
        raise MediaSourceError("invalid_source_identity")


class SoundCloudTracks:
    def __init__(self, catalogue: ISoundCloudCatalogue) -> None:
        self.catalogue = catalogue

    async def track(self, artist: str, slug: str) -> MediaCollection:
        """Read a complete public SoundCloud track."""
        _check(artist, r"[A-Za-z0-9_-]{1,160}")
        _check(slug, r"[A-Za-z0-9_-]{1,160}")
        result = await self.catalogue.read(
            f"https://soundcloud.com/{artist}/{slug}", extractor="Soundcloud"
        )
        if (
            len(result.items) != 1
            or result.items[0].kind is not MediaKind.AUDIO
        ):
            raise MediaSourceError("unexpected_soundcloud_media")
        return result

    async def collection(self, artist: str, slug: str) -> MediaCollection:
        """Read every member in a supported SoundCloud set."""
        _check(artist, r"[A-Za-z0-9_-]{1,160}")
        _check(slug, r"[A-Za-z0-9_-]{1,160}")
        return await self.catalogue.read(
            f"https://soundcloud.com/{artist}/sets/{slug}",
            extractor="SoundcloudSet",
        )

    async def short_link(self, code: str) -> MediaCollection:
        """Resolve the canonical track or set from a SoundCloud share code."""
        _check(code, r"[A-Za-z0-9_-]{1,48}")
        return await self.catalogue.read_short(
            f"https://on.soundcloud.com/{code}"
        )
