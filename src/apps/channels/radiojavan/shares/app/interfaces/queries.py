from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.radiojavan.shares.domain.targets import ShareKind
from src.shared.media.results import MediaAsset, MediaCollection


class IRadioJavanShares(Protocol):
    async def short_link(
        self,
        code: str,
        api_key: SecretStr | None = None,
        *,
        variant: ShareKind = "m",
    ) -> MediaAsset | MediaCollection: ...
