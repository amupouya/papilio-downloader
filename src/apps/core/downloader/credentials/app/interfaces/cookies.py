from typing import Protocol

from pydantic import SecretStr


class IYouTubeCredentials(Protocol):
    async def register(self, source: SecretStr) -> int: ...

    async def registered(self) -> bool: ...

    async def load(self) -> SecretStr: ...

    async def find(self) -> SecretStr | None: ...


class IYouTubeSession(Protocol):
    async def read(self) -> SecretStr | None: ...
