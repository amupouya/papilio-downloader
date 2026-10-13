from dishka import Provider, Scope, provide

from src.modules.messaging.outbox.app.messages import Outbox
from src.modules.messaging.outbox.infra.mysql import OutboxRepository
from src.modules.messaging.outbox.interfaces import IOutbox, OutboxData


class OutboxProvider(Provider):
    scope = Scope.REQUEST
    data = provide(OutboxRepository, provides=OutboxData)
    outbox = provide(Outbox, provides=IOutbox)
