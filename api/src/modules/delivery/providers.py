from dishka import Provider, Scope, provide

from src.modules.delivery.app.collections import OrderedDelivery
from src.modules.delivery.app.commands import DeliveryCommands
from src.modules.delivery.app.origins import ReceiptOrigins
from src.modules.delivery.app.queued import QueuedDelivery
from src.modules.delivery.app.references import TelegramReferences
from src.modules.delivery.infra.gateway import Gateway
from src.modules.delivery.infra.items import ItemRepository
from src.modules.delivery.infra.references import TelegramFileRepository
from src.modules.delivery.infra.work import DeliveryWorkRepository
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    IDeliveryWorkData,
    IOrderedDelivery,
    IQueuedDelivery,
    IReceiptOrigins,
    ITelegramFileData,
    ITelegramReferences,
    ItemData,
    TelegramGateway,
)
from src.modules.recognition.interfaces import RecognitionNotices


class DeliveryProvider(Provider):
    scope = Scope.APP
    queued = provide(
        QueuedDelivery, provides=IQueuedDelivery, scope=Scope.REQUEST
    )
    work_data = provide(
        DeliveryWorkRepository, provides=IDeliveryWorkData, scope=Scope.REQUEST
    )
    gateway = provide(Gateway, provides=TelegramGateway)
    recognition_notices = provide(Gateway, provides=RecognitionNotices)
    references = provide(
        TelegramReferences, provides=ITelegramReferences, scope=Scope.REQUEST
    )
    reference_data = provide(
        TelegramFileRepository, provides=ITelegramFileData, scope=Scope.REQUEST
    )

    @provide(provides=IDeliveryCommands, scope=Scope.REQUEST)
    def commands(
        self, gateway: TelegramGateway, references: ITelegramReferences
    ) -> DeliveryCommands:
        return DeliveryCommands(gateway, references)

    items = provide(ItemRepository, provides=ItemData, scope=Scope.REQUEST)
    origins = provide(
        ReceiptOrigins, provides=IReceiptOrigins, scope=Scope.REQUEST
    )

    @provide(provides=IOrderedDelivery, scope=Scope.REQUEST)
    def ordered(
        self,
        data: ItemData,
        gateway: TelegramGateway,
        references: ITelegramReferences,
    ) -> OrderedDelivery:
        return OrderedDelivery(data, gateway, references)
