from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.telegram.appearance.content.app.interfaces.images import (
    ITelegramImageRecords,
    ITelegramImages,
    ITelegramImageValidation,
)
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContent,
    ITelegramContentReaderService,
    ITelegramContentRecords,
)
from src.apps.telegram.appearance.content.app.services.images import (
    TelegramImages,
)
from src.apps.telegram.appearance.content.app.services.records import (
    TelegramContent,
)
from src.apps.telegram.appearance.content.app.services.uploads import (
    TelegramImageUpload,
)
from src.apps.telegram.appearance.content.infra.aiogram.photos import BotPhoto
from src.apps.telegram.appearance.content.infra.images.validation import (
    TelegramPhotoValidation,
)
from src.apps.telegram.appearance.content.infra.pg.repositories.images import (
    TelegramImageRepository,
)
from src.shared.infra.redis.store import RedisRecordCache

from .app.interfaces.cache import ITelegramContentCache
from .app.services.reader import TelegramContentReaderService
from .domain.dtos.snapshots import TelegramContentSnapshot
from .infra.pg.repositories.records import (
    TelegramContentRepository,
)


class TelegramContentProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramContentRepository, provides=ITelegramContentRecords
    )
    content = provide(TelegramContent, provides=ITelegramContent)
    query = provide(
        TelegramContentReaderService, provides=ITelegramContentReaderService
    )

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> ITelegramContentCache:
        return RedisRecordCache(
            redis, "downloader:telegram:content:v4:", TelegramContentSnapshot
        )

    image_records = provide(
        TelegramImageRepository, provides=ITelegramImageRecords
    )
    images = provide(TelegramImages, provides=ITelegramImages)
    validation = provide(
        TelegramPhotoValidation,
        provides=ITelegramImageValidation,
        scope=Scope.APP,
    )
    photo = provide(BotPhoto, provides=ITelegramPhoto, scope=Scope.APP)
    upload = provide(TelegramImageUpload)
