import re
from typing import Literal

from src.apps.channels.tiktok.videos.app.interfaces.catalogues import (
    ITikTokCatalogue,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def _check(value: str, pattern: str) -> None:
    if re.fullmatch(pattern, value) is None:
        raise MediaSourceError("invalid_source_identity")


class TikTokVideos:
    def __init__(self, catalogue: ITikTokCatalogue) -> None:
        self.catalogue = catalogue

    async def video(self, username: str, video_id: str) -> MediaCollection:
        """Read one public video as an original combined stream."""
        _check(username, r"[A-Za-z0-9_.]{1,40}")
        _check(video_id, r"[0-9]{1,24}")
        return await self._read(
            f"https://www.tiktok.com/@{username}/video/{video_id}",
            extractor="TikTok",
        )

    async def share(self, video_id: str) -> MediaCollection:
        """Open a legacy share/video link without needing the username."""
        _check(video_id, r"[0-9]{1,24}")
        return await self._read(
            f"https://www.tiktok.com/share/video/{video_id}/",
            extractor="TikTok",
        )

    async def short_link(
        self, code: str, *, host: Literal["vm", "vt", "web"] = "vm"
    ) -> MediaCollection:
        """Resolve the short forms supported by the native extractor."""
        _check(code, r"[A-Za-z0-9_]{1,48}")
        base = {
            "vm": "https://vm.tiktok.com",
            "vt": "https://vt.tiktok.com",
            "web": "https://www.tiktok.com/t",
        }[host]
        return await self._read(f"{base}/{code}/", extractor="TikTokVM")

    async def _read(self, url: str, *, extractor: str) -> MediaCollection:
        result = await self.catalogue.read(url, extractor=extractor)
        if (
            len(result.items) != 1
            or result.items[0].kind is not MediaKind.VIDEO
        ):
            raise MediaSourceError("unexpected_tiktok_media")
        return result
