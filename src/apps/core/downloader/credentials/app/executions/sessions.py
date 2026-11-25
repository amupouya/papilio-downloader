from dishka import AsyncContainer
from papilio.core.config import Settings
from papilio.infra.scopes import Inject, request_scoped
from pydantic import SecretStr

from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
)


class YouTubeSession:
    def __init__(self, container: AsyncContainer, settings: Settings) -> None:
        self.container = container
        self.settings = settings

    async def read(self) -> SecretStr | None:
        """Read the optional session and release request resources."""
        crypto = self.settings.crypto
        if crypto is None or not crypto.encryption_key:
            return None
        session = await self._read()
        return session

    @request_scoped
    async def _read(
        self, *, credentials: IYouTubeCredentials = Inject()
    ) -> SecretStr | None:
        session = await credentials.find()
        return session
