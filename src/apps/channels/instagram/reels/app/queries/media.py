from src.apps.channels.instagram.posts.domain.identities import check_post_code
from src.apps.channels.instagram.reels.app.interfaces.catalogues import (
    IReelsCatalogue,
)
from src.apps.channels.instagram.reels.domain.media import check_reel_media
from src.shared.media.results import MediaCollection


class InstagramReels:
    def __init__(self, catalogue: IReelsCatalogue) -> None:
        self.catalogue = catalogue

    async def reel(self, shortcode: str) -> MediaCollection:
        """Resolve the selected Reel as one original video."""
        return await self._read("reel", shortcode)

    async def shared_reel(self, code: str) -> MediaCollection:
        """Resolve a shared Reel without using a preview."""
        return await self._read("share/reel", code)

    async def _read(self, path: str, code: str) -> MediaCollection:
        check_post_code(code)
        page = await self.catalogue.read(path, code)
        check_reel_media(page)
        return page
