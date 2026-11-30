from src.apps.channels.tiktok.videos.app.interfaces.catalogues import (
    ITikTokCatalogue,
)
from src.apps.channels.tiktok.videos.domain.selection import (
    check_username,
    check_video_id,
    check_video_media,
)
from src.shared.media.results import MediaCollection


class TikTokVideos:
    def __init__(self, catalogue: ITikTokCatalogue) -> None:
        self.catalogue = catalogue

    async def video(
        self, username: str, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection:
        """Read one public video as an original combined stream."""
        check_username(username)
        check_video_id(video_id)
        result = await self.catalogue.read(
            f"https://www.tiktok.com/@{username}/video/{video_id}",
            extractor="TikTok",
            max_height=max_height,
        )
        check_video_media(result)
        return result

    async def share(
        self, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection:
        """Read one public video when the link only gives the post identity."""
        check_video_id(video_id)
        result = await self.catalogue.read(
            f"https://www.tiktok.com/@/video/{video_id}",
            extractor="TikTok",
            max_height=max_height,
        )
        check_video_media(result)
        return result
