from dishka import Provider, Scope, provide
from papilio.core.config import Settings

from src.apps.core.downloader.credentials.app.executions.sessions import (
    YouTubeSession,
)
from src.apps.core.downloader.credentials.app.interfaces.cache import (
    IYouTubeCredentialCache,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
    IYouTubeSession,
)
from src.apps.core.downloader.credentials.app.interfaces.records import (
    ICredentialRecords,
)
from src.apps.core.downloader.credentials.app.services.cookies import (
    YouTubeCredentials,
)

from .infra.pg.repositories.records import CredentialRepository
from .infra.redis.repositories.cookies import YouTubeCredentialCache


class CredentialProvider(Provider):
    scope = Scope.REQUEST

    records = provide(CredentialRepository, provides=ICredentialRecords)
    session = provide(
        YouTubeSession, scope=Scope.APP, provides=IYouTubeSession
    )
    cache = provide(
        YouTubeCredentialCache,
        scope=Scope.APP,
        provides=IYouTubeCredentialCache,
    )

    @provide
    def youtube(
        self,
        records: ICredentialRecords,
        cache: IYouTubeCredentialCache,
        settings: Settings,
    ) -> IYouTubeCredentials:
        key = settings.crypto.encryption_key if settings.crypto else None
        return YouTubeCredentials(records, cache, key)
