"""Select shared infrastructure for the application."""

from dishka import Provider, Scope, provide
from papilio.core.config import Settings, StorageConfig
from papilio.providers.db import PGProvider
from papilio.providers.http import HTTPProvider
from papilio.security.passwords import PasswordHasher

from src.bootstrap.providers.public_http import PublicHTTPProvider
from src.bootstrap.telegram import TelegramDispatcherProvider
from src.settings.config import DownloaderSettings
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.messenger.providers import MessengerProvider


class PasswordSettingsProvider(Provider):
    @provide(scope=Scope.APP)
    def hasher(self, settings: Settings) -> PasswordHasher:
        if settings.crypto is None:
            raise ValueError("Configure crypto.password_salt for Access")
        return PasswordHasher(settings.crypto.password_salt)


class StorageInfraProvider(Provider):
    @provide(scope=Scope.APP)
    def storage(self, settings: Settings) -> StorageConfig:
        return settings.storage


class ExtractionProvider(Provider):
    extractor = provide(YTDLP, scope=Scope.APP)


def infrastructure_providers(settings: DownloaderSettings) -> list[Provider]:
    """Bind infrastructure through native scopes.

    Args:
        settings: Validated application settings and discovery roots.
    Returns:
        The application-owned provider registrations.
    """
    if settings.db is None:
        raise ValueError("Configure db.dsn for the Access and Storage modules")
    providers: list[Provider] = [
        StorageInfraProvider(),
        PGProvider(settings.db),
        PasswordSettingsProvider(),
        MessengerProvider(),
        PublicHTTPProvider(),
        ExtractionProvider(),
        TelegramDispatcherProvider(settings.app.modules),
    ]
    if settings.http is not None:
        providers.append(
            HTTPProvider(
                settings.http.model_copy(update={"follow_redirects": False})
            )
        )
    return providers
