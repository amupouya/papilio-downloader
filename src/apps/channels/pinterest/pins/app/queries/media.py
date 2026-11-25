import re

from src.apps.channels.pinterest.pins.app.interfaces.catalogues import (
    IPinterestPinCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def _check(value: str, pattern: str) -> None:
    if re.fullmatch(pattern, value) is None:
        raise MediaSourceError("invalid_source_identity")


class PinterestPins:
    def __init__(self, catalogue: IPinterestPinCatalogue) -> None:
        self.catalogue = catalogue

    async def pin(self, pin_id: str) -> MediaCollection:
        """Read the original file or ordered media from a pin."""
        _check(pin_id, r"[A-Za-z0-9_-]{1,48}")
        return await self.catalogue.read(
            f"https://www.pinterest.com/pin/{pin_id}/"
        )

    async def short_link(self, code: str) -> MediaCollection:
        """Resolve a Pinterest short link through the native pin resolver."""
        _check(code, r"[A-Za-z0-9_-]{1,48}")
        return await self.catalogue.read(f"https://pin.it/{code}")
