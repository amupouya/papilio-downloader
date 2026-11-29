from dishka import Provider, Scope, alias, provide

from src.apps.telegram.audience.promotions.app.commands.records import (
    TelegramPromotions,
)
from src.apps.telegram.audience.promotions.app.interfaces.records import (
    IPromotionChannels,
    IPromotionQueries,
    IPromotionRecords,
    ITelegramPromotions,
)
from src.apps.telegram.audience.promotions.app.services.records import (
    PromotionRecords,
)
from src.apps.telegram.audience.promotions.infra.aiogram.channels import (
    TelegramPromotionChannels,
)

from .infra.pg.repositories.records import (
    PromotionRepository,
)


class TelegramPromotionProvider(Provider):
    scope = Scope.REQUEST

    records = provide(PromotionRepository, provides=IPromotionRecords)
    service = provide(PromotionRecords)
    queries = alias(PromotionRecords, provides=IPromotionQueries)
    promotions = provide(TelegramPromotions, provides=ITelegramPromotions)
    channels = provide(
        TelegramPromotionChannels, provides=IPromotionChannels, scope=Scope.APP
    )
