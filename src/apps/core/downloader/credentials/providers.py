from dishka import Provider, Scope, provide
from papilio.core.config import Settings

from src.apps.core.downloader.credentials.app.interfaces.cache import (
    IYouTubeCredentialCache,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeCredentials,
)
from src.apps.core.downloader.credentials.app.interfaces.records import (
    ICredentialRecords,
)
from src.apps.core.downloader.credentials.app.services.cookies import (
    YouTubeCredentials,
)
from src.apps.core.downloader.credentials.domain.errors import CredentialError

from .infra.pg.repositories.records import CredentialRepository
from .infra.redis.repositories.cookies import YouTubeCredentialCache


class CredentialProvider(Provider):
    scope = Scope.REQUEST

    records = provide(CredentialRepository, provides=ICredentialRecords)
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
        if settings.crypto is None or not settings.crypto.encryption_key:
            raise CredentialError("credential_encryption_key_required")
        return YouTubeCredentials(
            records, cache, settings.crypto.encryption_key
        )
