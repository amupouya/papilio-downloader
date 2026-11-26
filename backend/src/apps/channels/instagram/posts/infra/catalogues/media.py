from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.instagram.client import InstagramEmbed
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class PostsCatalogue:
    def __init__(
        self, gallery: GalleryCatalogue, embed: InstagramEmbed
    ) -> None:
        self.gallery = gallery
        self.embed = embed

    async def read(self, path: str, code: str) -> MediaCollection:
        """Extract original posts from its native provider route."""
        if (
            path == "p"
            and (media := await self.embed.read("p", code)) is not None
        ):
            result = media
        elif (
            path == "share/p"
            and (media := await self.embed.shared("p", code)) is not None
        ):
            result = media
        else:
            path = f"{path}/{code}/"
            media = await self.gallery.read(
                instagram_request(path, subcategory="post"),
                media_hosts=INSTAGRAM_MEDIA_HOSTS,
            )
            result = media
        return result
