from src.apps.channels.instagram.posts.app.interfaces.catalogues import (
    IPostsCatalogue,
)
from src.apps.channels.instagram.posts.domain.identities import check_post_code
from src.shared.media.results import MediaCollection


class InstagramPosts:
    def __init__(self, catalogue: IPostsCatalogue) -> None:
        self.catalogue = catalogue

    async def post(self, shortcode: str) -> MediaCollection:
        """Resolve every original item of one post in source order."""
        return await self._read("p", shortcode)

    async def shared_post(self, code: str) -> MediaCollection:
        """Resolve a shared post and keep every carousel item."""
        return await self._read("share/p", code)

    async def _read(self, path: str, code: str) -> MediaCollection:
        check_post_code(code)
        page = await self.catalogue.read(path, code)
        return page
