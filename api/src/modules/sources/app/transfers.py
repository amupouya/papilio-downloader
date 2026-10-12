from urllib.parse import urlsplit

from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.interfaces import (
    DirectFileEngine,
    ExtractorEngine,
    Progress,
)


class SourceTransfers:
    def __init__(self, direct: DirectFileEngine, extractor: ExtractorEngine):
        self.direct, self.extractor = direct, extractor

    def validate(self, url: str) -> str:
        return validate_url(url)

    async def download(
        self, id: str, token: str, url: str, progress: Progress
    ) -> tuple[int, str]:
        self.validate(url)
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
        if (
            host == "spotify.com"
            or host.endswith(".spotify.com")
            or host == "spotify.link"
        ):
            raise TransferFailed("spotify_unavailable")
        platforms = (
            "youtube.com",
            "youtu.be",
            "instagram.com",
            "soundcloud.com",
        )
        engine = (
            self.extractor
            if any(
                host == name or host.endswith("." + name) for name in platforms
            )
            else self.direct
        )
        result = await engine.download(id, token, url, progress)
        return result
