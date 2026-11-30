from typing import Protocol

from src.shared.media.results import MediaCollection


class IInstagramStories(Protocol):
    async def story(
        self, username: str, media_id: str | None = None
    ) -> MediaCollection: ...
