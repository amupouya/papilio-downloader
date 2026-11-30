from typing import Protocol

from src.shared.media.results import MediaCollection


class IXPosts(Protocol):
    async def post(self, status_id: str) -> MediaCollection: ...
