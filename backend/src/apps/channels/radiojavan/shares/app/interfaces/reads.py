from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.radiojavan.shares.domain.models.targets import ShareKind
from src.shared.media.results import MediaCollection


class IRadioJavanShares(Protocol):
    async def short_link(
        self,
        code: str,
        api_key: SecretStr | None = None,
        *,
        variant: ShareKind = "m",
    ) -> MediaCollection: ...
