from typing import Protocol


class Dependencies(Protocol):
    async def ready(self) -> bool: ...
