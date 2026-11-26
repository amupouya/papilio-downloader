from typing import Protocol


class IPublicLinkExpander(Protocol):
    async def expand(
        self,
        url: str,
        *,
        aliases: tuple[str, ...],
        destinations: tuple[str, ...],
    ) -> str:
        """Expand an approved short link to an approved source host."""
        ...
