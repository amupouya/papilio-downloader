from typing import Protocol


class Dependencies(Protocol):
    async def ready(self) -> bool: ...


class IHealthQueries(Protocol):
    async def ready(self) -> bool: ...
