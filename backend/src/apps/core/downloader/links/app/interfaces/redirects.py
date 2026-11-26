from typing import Protocol


class ILinkRedirect(Protocol):
    async def location(self, url: str) -> str: ...
