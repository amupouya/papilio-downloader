import re

from src.apps.channels.instagram.catalogue.app.interfaces.catalogues import (
    IInstagramCatalogue,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramReels:
    def __init__(self, catalogue: IInstagramCatalogue) -> None:
        self.catalogue = catalogue

    async def reel(self, shortcode: str) -> MediaCollection:
        """Resolve the selected Reel as one original video."""
        return await self._read("reel", shortcode)

    async def shared_reel(self, code: str) -> MediaCollection:
        """Resolve a shared Reel without using a preview."""
        return await self._read("share/reel", code)

    async def _read(self, path: str, code: str) -> MediaCollection:
        if not re.fullmatch(r"[A-Za-z0-9_-]{3,48}", code):
            raise MediaSourceError("invalid_source_identity")
        page = await self.catalogue.read(
            f"https://www.instagram.com/{path}/{code}/"
        )
        if len(page.items) != 1 or page.items[0].kind is not MediaKind.VIDEO:
            raise MediaSourceError("unexpected_reel_media")
        return page
