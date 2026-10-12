from dishka import Provider, Scope, provide

from src.modules.delivery.app.commands import DeliveryCommands
from src.modules.delivery.infra.gateway import Gateway
from src.modules.delivery.interfaces import IDeliveryCommands, TelegramGateway


class DeliveryProvider(Provider):
    scope = Scope.APP
    gateway = provide(Gateway, provides=TelegramGateway)
    commands = provide(DeliveryCommands, provides=IDeliveryCommands)
