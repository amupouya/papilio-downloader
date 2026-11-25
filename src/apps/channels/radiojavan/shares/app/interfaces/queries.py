from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset, MediaCollection


class IRadioJavanShares(Protocol):
    async def short_link(
        self, code: str, api_key: SecretStr | None = None
    ) -> MediaAsset | MediaCollection: ...
