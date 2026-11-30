from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset


class IRadioJavanRecordings(Protocol):
    async def song(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset: ...

    async def video(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset: ...

    async def podcast(
        self, slug: str, api_key: SecretStr | None = None
    ) -> MediaAsset: ...
