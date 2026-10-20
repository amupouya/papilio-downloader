from dishka import Provider, Scope, alias, provide
from papilio.core.bootstrap import Bootstrapper
from papilio.core.config import RedisConfig, Settings
from papilio.providers.base import CoreProvider
from papilio.providers.db import MySQLProvider
from papilio.providers.redis import RedisProvider

from src.config.settings import DownloaderSettings, ObjectStorage, Runtime
from src.config.task_publication import NativeTaskPublication
from src.modules.messaging.outbox.public import MessageTransport


class RuntimeProvider(Provider):
    publication = provide(
        NativeTaskPublication, provides=MessageTransport, scope=Scope.APP
    )
    settings = alias(Settings, provides=DownloaderSettings)

    @provide(scope=Scope.APP)
    def object_storage(self, settings: DownloaderSettings) -> ObjectStorage:
        return settings.object_storage

    @provide(scope=Scope.APP)
    def runtime(self, settings: DownloaderSettings) -> Runtime:
        return settings.downloader


def infrastructure_providers(settings: DownloaderSettings):
    if settings.db is None:
        raise ValueError("MySQL configuration required")
    return [
        MySQLProvider(settings.db),
        RedisProvider(
            RedisConfig(
                url=settings.tasks.url,
                max_connections=4,
                socket_timeout=5,
                socket_connect_timeout=5,
                health_check_interval=30,
            )
        ),
        RuntimeProvider(),
    ]


def task_providers(settings: DownloaderSettings):
    return [
        CoreProvider(settings),
        *infrastructure_providers(settings),
        *Bootstrapper(settings.app.modules).boot_providers(),
    ]
