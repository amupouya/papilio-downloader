"""Select shared infrastructure for the application."""

from dishka import Provider, Scope, provide
from faststream.nats import NatsBroker
from papilio.core.config import Settings, StorageConfig
from papilio.infra.db.uow import PGUnitOfWork
from papilio.infra.redis.client import RedisClient
from papilio.providers.db import PGProvider
from papilio.providers.http import HTTPProvider
from papilio.providers.redis import RedisProvider
from papilio.security.passwords import PasswordHasher
from papilio_tasks.apps.outbox import Outbox, OutboxWriter

from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.instagram import (
    InstagramDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.ph import (
    PHDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.pinterest import (
    PinterestDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.radiojavan import (
    RadioJavanDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.soundcloud import (
    SoundCloudDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.spotify import (
    SpotifyDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.threads import (
    ThreadsDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.tiktok import (
    TikTokDownloadSource,
)
from src.apps.core.downloader.download.infra.channels.x import XDownloadSource
from src.apps.core.downloader.download.infra.channels.youtube import (
    YouTubeDownloadSource,
)
from src.bootstrap.outbox import create_outbox
from src.bootstrap.providers.public_http import PublicHTTPProvider
from src.bootstrap.telegram import TelegramDispatcherProvider
from src.downloads.providers import DownloadHandlerProvider
from src.settings.config import DownloaderSettings, DownloadRoutingConfig
from src.shared.http.interfaces.links import IPublicLinkExpander
from src.shared.infra.extraction.process import ExtractorProcess
from src.shared.infra.gallerydl.client import GalleryDL
from src.shared.infra.gallerydl.tiktok import TikTokGallery
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.http.links import PublicLinkExpander
from src.shared.infra.instagram.client import InstagramEmbed
from src.shared.infra.instagram.feed import InstagramReelFeed
from src.shared.infra.media.catalogues import GalleryCatalogue, NativeCatalogue
from src.shared.infra.soundcloud.identity import SoundCloudIdentity
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.messenger.providers import MessengerProvider


class PasswordSettingsProvider(Provider):
    @provide(scope=Scope.APP)
    def hasher(self, settings: Settings) -> PasswordHasher:
        if settings.crypto is None:
            raise ValueError("Configure crypto.password_salt for Access")
        return PasswordHasher(settings.crypto.password_salt)


class DownloadRoutingProvider(Provider):
    def __init__(self, config: DownloadRoutingConfig) -> None:
        super().__init__()
        self.config = config

    @provide(scope=Scope.APP)
    def routing(self) -> DownloadRoutingConfig:
        return self.config


class StorageInfraProvider(Provider):
    @provide(scope=Scope.APP)
    def storage(self, settings: Settings) -> StorageConfig:
        return settings.storage


class OutboxProvider(Provider):
    @provide(scope=Scope.APP)
    def runtime(self, settings: Settings) -> Outbox:
        """Bind configured publishers without opening the relay."""
        return create_outbox(settings)

    @provide(scope=Scope.REQUEST)
    def writer(self, unit: PGUnitOfWork, runtime: Outbox) -> OutboxWriter:
        """Use the same SQL session as the job record."""
        return runtime.writer(unit.session)


class ExtractionProvider(Provider):
    scope = Scope.APP

    def __init__(self, proxy_port: int | None = None) -> None:
        super().__init__()
        self.proxy_port = proxy_port

    @provide
    def process(self) -> ExtractorProcess:
        return ExtractorProcess(self.proxy_port)

    gallery = provide(GalleryDL)
    gallery_catalogue = provide(GalleryCatalogue)
    tiktok_gallery = provide(TikTokGallery)
    native_catalogue = provide(NativeCatalogue)
    links = provide(PublicLinkExpander, provides=IPublicLinkExpander)
    catalogue_http = provide(CatalogueHTTP)
    soundcloud_identity = provide(SoundCloudIdentity)
    instagram_embed = provide(InstagramEmbed)
    instagram_reel_feed = provide(InstagramReelFeed)

    @provide
    def extractor(self, process: ExtractorProcess) -> YTDLP:
        return YTDLP(process)


class ChannelDownloadsProvider(Provider):
    scope = Scope.APP

    instagram = provide(InstagramDownloadSource, provides=IDownloadSource)
    ph = provide(PHDownloadSource, provides=IDownloadSource)
    pinterest = provide(PinterestDownloadSource, provides=IDownloadSource)
    radiojavan = provide(RadioJavanDownloadSource, provides=IDownloadSource)
    soundcloud = provide(SoundCloudDownloadSource, provides=IDownloadSource)
    spotify = provide(SpotifyDownloadSource, provides=IDownloadSource)
    tiktok = provide(TikTokDownloadSource, provides=IDownloadSource)
    threads = provide(ThreadsDownloadSource, provides=IDownloadSource)
    x = provide(XDownloadSource, provides=IDownloadSource)
    youtube = provide(YouTubeDownloadSource, provides=IDownloadSource)


class EventsBrokerProvider(Provider):
    def __init__(self, broker: NatsBroker | None = None) -> None:
        super().__init__()
        self._broker = broker

    @provide(scope=Scope.APP)
    def broker(self) -> NatsBroker | None:
        return self._broker


class DisabledRedisProvider(Provider):
    @provide(scope=Scope.APP)
    def redis(self) -> RedisClient | None:
        return None


def infrastructure_providers(
    settings: DownloaderSettings, *, broker: NatsBroker | None = None
) -> list[Provider]:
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
        DownloadRoutingProvider(settings.download_routing),
        EventsBrokerProvider(broker),
        PGProvider(settings.db),
        OutboxProvider(),
        PasswordSettingsProvider(),
        MessengerProvider(settings.telegram_api),
        PublicHTTPProvider(settings.download_proxy_port),
        ExtractionProvider(settings.download_proxy_port),
        TelegramDispatcherProvider(settings.app.modules),
    ]
    if "src.apps.core" in settings.app.modules:
        providers.append(DownloadHandlerProvider())
    if {"src.apps.core", "src.apps.channels"}.issubset(settings.app.modules):
        providers.append(ChannelDownloadsProvider())
    if settings.http is not None:
        providers.append(
            HTTPProvider(
                settings.http.model_copy(update={"follow_redirects": False})
            )
        )
    if settings.redis is None:
        providers.append(DisabledRedisProvider())
    else:
        aliases = Provider(scope=Scope.APP)
        aliases.alias(RedisClient, provides=RedisClient | None)
        providers.extend((RedisProvider(settings.redis), aliases))
    return providers
