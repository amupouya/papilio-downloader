from typing import Protocol

from pydantic import SecretStr

from src.apps.core.access.tokens.domain.results.issued import IssuedToken
from src.apps.core.users.profiles.domain.models.records import UserProfileModel


class IMiniAppProof(Protocol):
    def verify(self, token: SecretStr, init_data: SecretStr) -> int: ...


class IMiniAppSessions(Protocol):
    async def issue(
        self, bot_id: int, init_data: SecretStr
    ) -> IssuedToken: ...

    async def verify(self, bot_id: int, bearer: str) -> UserProfileModel: ...
