import re

from src.apps.channels.instagram.catalogue.app.interfaces.catalogues import (
    IInstagramCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class InstagramPosts:
    def __init__(self, catalogue: IInstagramCatalogue) -> None:
        self.catalogue = catalogue

    async def post(self, shortcode: str) -> MediaCollection:
        """Resolve every original item of one post in source order."""
        return await self._read("p", shortcode)

    async def shared_post(self, code: str) -> MediaCollection:
        """Resolve a shared post and keep every carousel item."""
        return await self._read("share/p", code)

    async def _read(self, path: str, code: str) -> MediaCollection:
        if not re.fullmatch(r"[A-Za-z0-9_-]{3,48}", code):
            raise MediaSourceError("invalid_source_identity")
        return await self.catalogue.read(
            f"https://www.instagram.com/{path}/{code}/"
        )
