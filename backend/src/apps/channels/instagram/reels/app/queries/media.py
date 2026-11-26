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
        check_post_code(shortcode)
        result = await self.catalogue.read("reel", shortcode)
        check_reel_media(result)
        return result

    async def shared_reel(self, code: str) -> MediaCollection:
        """Resolve a shared Reel without using a preview."""
        check_post_code(code)
        result = await self.catalogue.read("share/reel", code)
        check_reel_media(result)
        return result
