from urllib.parse import urlencode

from pydantic import ValidationError

from src.apps.channels.radiojavan.shares.domain.models.targets import (
    ShareKind,
    ShareTarget,
)
from src.apps.channels.radiojavan.shares.infra.http.mappers import ShareMapper
from src.apps.channels.radiojavan.shares.infra.http.schemas import Deeplink
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError


class RadioJavanShareLinks:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def resolve(self, code: str, *, variant: ShareKind) -> ShareTarget:
        """Resolve the short link using Radio Javan's public lookup.

        Args:
            code: Validated provider short code.
            variant: The original share path.
        Returns:
            The provider's typed catalogue identity.
        Raises:
            MediaSourceError: The share is rejected or has no target.
        """
        params = urlencode({"url": f"https://rj.app/{variant}/{code}"})
        url = f"https://www.radiojavan.com/api2/deeplink?{params}"
        try:
            target = Deeplink.model_validate_json(
                await self.http.read(url, max_bytes=64 * 1024)
            )
        except ValidationError:
            raise MediaSourceError("invalid_radiojavan_deeplink") from None
        return ShareMapper.target(target)
