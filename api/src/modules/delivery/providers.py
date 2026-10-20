from dishka import Provider, Scope, provide

from src.modules.delivery.app.collections import OrderedDelivery
from src.modules.delivery.app.commands import DeliveryCommands
from src.modules.delivery.app.origins import ReceiptOrigins
from src.modules.delivery.infra.gateway import Gateway
from src.modules.delivery.infra.items import ItemRepository
from src.modules.delivery.interfaces import (
    IDeliveryCommands,
    IOrderedDelivery,
    IReceiptOrigins,
    ItemData,
    TelegramGateway,
)
from src.modules.recognition.interfaces import RecognitionNotices


class DeliveryProvider(Provider):
    scope = Scope.APP
    gateway = provide(Gateway, provides=TelegramGateway)
    recognition_notices = provide(Gateway, provides=RecognitionNotices)
    commands = provide(DeliveryCommands, provides=IDeliveryCommands)
    items = provide(ItemRepository, provides=ItemData, scope=Scope.REQUEST)
    origins = provide(
        ReceiptOrigins, provides=IReceiptOrigins, scope=Scope.REQUEST
    )
    ordered = provide(
        OrderedDelivery, provides=IOrderedDelivery, scope=Scope.REQUEST
    )
