from src.apps.channels.tiktok.photos.domain.selection import (
    TikTokPhotoSelection,
)
from src.shared.infra.gallerydl.tiktok import TikTokGallery
from src.shared.media.results import MediaCollection


class TikTokPhotoCatalogue:
    def __init__(self, catalogue: TikTokGallery) -> None:
        self.catalogue = catalogue

    async def post(
        self, identity: str, *, owner: str | None = None
    ) -> MediaCollection:
        """Read every slide in source order and the optional original audio.

        Args:
            identity: Validated numeric public post identity.
            owner: Creator handle when the incoming link includes it.
        Returns:
            An ordered collection with at least one photo.
        Raises:
            MediaSourceError: The public photo post cannot be read completely.
        """
        result = await self.catalogue.read(
            f"https://www.tiktok.com/@{owner or ''}/photo/{identity}"
        )
        TikTokPhotoSelection.check(result)
        return result
