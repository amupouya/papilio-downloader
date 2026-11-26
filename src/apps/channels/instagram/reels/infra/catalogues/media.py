from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.instagram.client import InstagramEmbed
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class ReelsCatalogue:
    def __init__(
        self, gallery: GalleryCatalogue, embed: InstagramEmbed
    ) -> None:
        self.gallery = gallery
        self.embed = embed

    async def read(self, path: str, code: str) -> MediaCollection:
        """Extract original reels from its native provider route."""
        if (
            path == "reel"
            and (media := await self.embed.read("reel", code)) is not None
        ):
            result = media
        elif (
            path == "share/reel"
            and (media := await self.embed.shared("reel", code)) is not None
        ):
            result = media
        else:
            path = f"{path}/{code}/"
            media = await self.gallery.read(
                instagram_request(path, subcategory="reel"),
                media_hosts=INSTAGRAM_MEDIA_HOSTS,
            )
            result = media
        return result
