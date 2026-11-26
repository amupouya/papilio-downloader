from src.apps.channels.instagram.stories.infra.http.viewer import (
    InstagramStoryViewer,
)
from src.shared.infra.gallerydl.instagram import (
    INSTAGRAM_MEDIA_HOSTS,
    instagram_request,
)
from src.shared.infra.media.catalogues import GalleryCatalogue
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


class StoriesCatalogue:
    def __init__(
        self, gallery: GalleryCatalogue, viewer: InstagramStoryViewer
    ) -> None:
        self.gallery = gallery
        self.viewer = viewer

    async def read(
        self, username: str, media_id: str | None
    ) -> MediaCollection:
        """Extract original stories from its native provider route."""
        path = f"stories/{username}/"
        if media_id is not None:
            path += f"{media_id}/"
        try:
            result = await self.gallery.read(
                instagram_request(path, subcategory="stories"),
                media_hosts=INSTAGRAM_MEDIA_HOSTS,
            )
        except MediaSourceError as error:
            if str(error) not in {
                "source_authentication_required",
                "extraction_failed",
                "gallery_unavailable",
                "no_selected_media",
                "transfer_failed",
                "incomplete_gallery",
            }:
                raise
            result = await self.viewer.read(username, media_id)
        return result
