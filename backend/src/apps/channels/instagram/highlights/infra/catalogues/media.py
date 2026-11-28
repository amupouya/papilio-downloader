from base64 import urlsafe_b64encode

from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.instagram.feed import InstagramReelFeed
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class HighlightsCatalogue:
    def __init__(
        self, gallery: GalleryCatalogue, feed: InstagramReelFeed
    ) -> None:
        self.gallery = gallery
        self.feed = feed

    async def read(
        self, highlight_id: str, media_id: str | None
    ) -> MediaCollection:
        """Extract original highlights from its native provider route."""
        try:
            result = await self.feed.highlight(highlight_id, media_id)
        except MediaSourceError as error:
            if str(error) not in {
                "catalogue_http_401",
                "catalogue_http_403",
                "catalogue_http_404",
                "catalogue_timeout",
                "instagram_public_reel_unavailable",
                "transfer_failed",
            }:
                raise
            if media_id is None:
                path = f"stories/highlights/{highlight_id}/"
            else:
                share_id = (
                    urlsafe_b64encode(f"highlight:{highlight_id}".encode())
                    .decode()
                    .rstrip("=")
                )
                path = f"s/{share_id}?story_media_id={media_id}"
            result = await self.gallery.read(
                instagram_request(path, subcategory="highlights"),
                media_hosts=INSTAGRAM_MEDIA_HOSTS,
            )
        return result
