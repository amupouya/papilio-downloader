from typing import Protocol

from src.shared.media.results import MediaCollection


class IInstagramPosts(Protocol):
    async def post(self, shortcode: str) -> MediaCollection: ...

    async def shared_post(self, code: str) -> MediaCollection: ...
