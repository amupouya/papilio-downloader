from src.apps.channels.tiktok.videos.app.interfaces.catalogues import (
    ITikTokCatalogue,
)
from src.apps.channels.tiktok.videos.domain.selection import (
    ShortLinkHost,
    check_share_code,
    check_username,
    check_video_id,
    check_video_media,
)
from src.shared.media.results import MediaCollection


class TikTokVideos:
    def __init__(self, catalogue: ITikTokCatalogue) -> None:
        self.catalogue = catalogue

    async def video(self, username: str, video_id: str) -> MediaCollection:
        """Read one public video as an original combined stream."""
        check_username(username)
        check_video_id(video_id)
        result = await self.catalogue.read(
            f"https://www.tiktok.com/@{username}/video/{video_id}",
            extractor="TikTok",
        )
        check_video_media(result)
        return result

    async def share(self, video_id: str) -> MediaCollection:
        """Open a legacy share/video link without needing the username."""
        check_video_id(video_id)
        result = await self.catalogue.read(
            f"https://www.tiktok.com/share/video/{video_id}/",
            extractor="TikTok",
        )
        check_video_media(result)
        return result

    async def short_link(
        self, code: str, *, host: ShortLinkHost = "vm"
    ) -> MediaCollection:
        """Resolve the short forms supported by the native extractor."""
        check_share_code(code)
        base = {
            "vm": "https://vm.tiktok.com",
            "vt": "https://vt.tiktok.com",
            "web": "https://www.tiktok.com/t",
        }[host]
        result = await self.catalogue.read(
            f"{base}/{code}/", extractor="TikTokVM"
        )
        check_video_media(result)
        return result
