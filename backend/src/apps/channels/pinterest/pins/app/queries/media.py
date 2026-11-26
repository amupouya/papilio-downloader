from src.apps.channels.pinterest.pins.app.interfaces.catalogues import (
    IPinterestPinCatalogue,
)
from src.apps.channels.pinterest.pins.domain.identities import check_pin_code
from src.shared.media.results import MediaCollection


class PinterestPins:
    def __init__(self, catalogue: IPinterestPinCatalogue) -> None:
        self.catalogue = catalogue

    async def pin(self, pin_id: str) -> MediaCollection:
        """Read the original file or ordered media from a pin."""
        check_pin_code(pin_id)
        result = await self.catalogue.read(
            f"https://www.pinterest.com/pin/{pin_id}/"
        )
        return result

    async def short_link(self, code: str) -> MediaCollection:
        """Resolve a Pinterest short link through the native pin resolver."""
        check_pin_code(code)
        result = await self.catalogue.read(f"https://pin.it/{code}")
        return result
