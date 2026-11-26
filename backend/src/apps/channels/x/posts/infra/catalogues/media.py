from src.apps.channels.x.posts.infra.http.embed import XPostEmbed
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.results import MediaCollection


class XPostCatalogue:
    def __init__(self, catalogue: GalleryCatalogue, embed: XPostEmbed) -> None:
        self.catalogue = catalogue
        self.embed = embed

    async def read(self, post_id: str) -> MediaCollection:
        """Resolve ordered post media through the public embed or gallery."""
        if (media := await self.embed.read(post_id)) is not None:
            result = media
        else:
            request = GalleryRequest(
                url=f"https://x.com/i/web/status/{post_id}",
                category="twitter",
                subcategories=("tweet",),
                hosts=("x.com", "twitter.com", "twimg.com"),
            )
            result = await self.catalogue.read(
                request, media_hosts=("twimg.com",)
            )
        return result
