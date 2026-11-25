from pydantic import SecretStr

from src.apps.channels.radiojavan.catalogue.app.interfaces.catalogues import (
    IRadioJavanCatalogue,
)
from src.apps.channels.radiojavan.catalogue.domain.identities import (
    check_identity,
)
from src.shared.media.results import MediaAsset


class RadioJavanRecordings:
    def __init__(self, catalogue: IRadioJavanCatalogue) -> None:
        self.catalogue = catalogue

    async def song(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset:
        """Select the original audio for a song by its public slug."""
        check_identity(slug)
        asset = await self.catalogue.media("mp3", slug, api_key)
        return asset

    async def video(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset:
        """Select an original video by its public slug."""
        check_identity(slug)
        asset = await self.catalogue.media("video", slug, api_key)
        return asset

    async def podcast(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset:
        """Select the original audio for an episode by its public slug."""
        check_identity(slug)
        asset = await self.catalogue.media("podcast", slug, api_key)
        return asset
