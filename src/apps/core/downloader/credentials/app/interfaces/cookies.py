from typing import Protocol

from pydantic import SecretStr


class IYouTubeCredentials(Protocol):
    async def register(self, source: SecretStr) -> int: ...

    async def load(self) -> SecretStr: ...
