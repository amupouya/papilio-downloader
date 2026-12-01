from dishka import Provider, Scope, alias, provide

from src.apps.telegram.audience.promotions.app.interfaces.promotions import (
    IPromotionChannels,
    IPromotionReaderService,
    IPromotionRecords,
    ITelegramPromotions,
)
from src.apps.telegram.audience.promotions.app.services.crud import (
    PromotionService,
)
from src.apps.telegram.audience.promotions.app.services.edit import (
    TelegramPromotions,
)
from src.apps.telegram.audience.promotions.infra.aiogram.channels import (
    TelegramPromotionChannels,
)

from .infra.pg.repositories.crud import (
    PromotionRepository,
)


class TelegramPromotionProvider(Provider):
    scope = Scope.REQUEST

    records = provide(PromotionRepository, provides=IPromotionRecords)
    service = provide(PromotionService)
    queries = alias(PromotionService, provides=IPromotionReaderService)
    promotions = provide(TelegramPromotions, provides=ITelegramPromotions)
    channels = provide(
        TelegramPromotionChannels, provides=IPromotionChannels, scope=Scope.APP
    )
