from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaCollection


class IAudioCatalogue(Protocol):
    async def read(
        self, video_id: str, *, session: SecretStr | None = None
    ) -> MediaCollection: ...
