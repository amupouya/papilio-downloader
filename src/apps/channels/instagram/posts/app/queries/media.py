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
        check_post_code(shortcode)
        result = await self.catalogue.read("p", shortcode)
        return result

    async def shared_post(self, code: str) -> MediaCollection:
        """Resolve a shared post and keep every carousel item."""
        check_post_code(code)
        result = await self.catalogue.read("share/p", code)
        return result
