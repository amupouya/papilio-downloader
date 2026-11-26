from src.apps.channels.x.spaces.app.interfaces.catalogues import (
    ISpaceCatalogue,
)
from src.apps.channels.x.spaces.domain.identities import check_space_id
from src.shared.media.results import MediaCollection


class XSpaces:
    def __init__(self, catalogue: ISpaceCatalogue) -> None:
        self.catalogue = catalogue

    async def replay(self, space_id: str) -> MediaCollection:
        """Read a complete recorded Space."""
        check_space_id(space_id)
        result = await self.catalogue.read(
            f"https://x.com/i/spaces/{space_id}", extractor="TwitterSpaces"
        )
        return result
