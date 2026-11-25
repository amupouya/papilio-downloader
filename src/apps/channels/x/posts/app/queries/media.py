import re

from src.apps.channels.x.posts.app.interfaces.catalogues import IXPostCatalogue
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def _check(value: str, pattern: str) -> None:
    if re.fullmatch(pattern, value) is None:
        raise MediaSourceError("invalid_source_identity")


class XPosts:
    def __init__(self, catalogue: IXPostCatalogue) -> None:
        self.catalogue = catalogue

    async def post(self, status_id: str) -> MediaCollection:
        """Read original tweet media in post order."""
        _check(status_id, r"[0-9]{1,24}")
        return await self.catalogue.read(
            f"https://x.com/i/web/status/{status_id}"
        )
