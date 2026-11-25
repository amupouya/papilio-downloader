from src.apps.channels.instagram.catalogue.domain.identities import (
    check_shortcode,
)
from src.apps.channels.instagram.catalogue.interfaces import (
    IInstagramCatalogue,
)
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
        check_shortcode(code)
        return await self.catalogue.read(
            f"https://www.instagram.com/{path}/{code}/"
        )
