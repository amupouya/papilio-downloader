from typing import Protocol

from pydantic import SecretStr

from src.shared.media.results import MediaAsset


class IYouTubeAudio(Protocol):
    async def select(
        self, video_id: str, *, session: SecretStr | None = None
    ) -> MediaAsset: ...
