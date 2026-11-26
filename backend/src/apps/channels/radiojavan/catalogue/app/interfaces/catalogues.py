from typing import Literal, Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset

RadioJavanType = Literal["mp3", "video", "podcast"]


class IRadioJavanCatalogue(Protocol):
    async def media(
        self,
        kind: RadioJavanType,
        identity: str,
        api_key: SecretStr | None = None,
    ) -> MediaAsset: ...
