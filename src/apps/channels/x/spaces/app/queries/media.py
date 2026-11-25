import re

from src.apps.channels.x.spaces.app.interfaces.catalogues import (
    ISpaceCatalogue,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection


def _check(value: str, pattern: str) -> None:
    if re.fullmatch(pattern, value) is None:
        raise MediaSourceError("invalid_source_identity")


class XSpaces:
    def __init__(self, catalogue: ISpaceCatalogue) -> None:
        self.catalogue = catalogue

    async def replay(self, space_id: str) -> MediaCollection:
        """Read a complete recorded Space."""
        _check(space_id, r"[A-Za-z0-9]{13}")
        return await self.catalogue.read(
            f"https://x.com/i/spaces/{space_id}", extractor="TwitterSpaces"
        )
