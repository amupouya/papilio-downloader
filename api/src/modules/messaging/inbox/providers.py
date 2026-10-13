from dishka import Provider, Scope, provide

from src.config.settings import Runtime
from src.modules.messaging.inbox.app.receipts import Inbox
from src.modules.messaging.inbox.infra.mysql import InboxRepository
from src.modules.messaging.inbox.interfaces import IInbox, InboxData
from src.modules.messaging.outbox.public import IOutbox


class InboxProvider(Provider):
    scope = Scope.REQUEST
    data = provide(InboxRepository, provides=InboxData)

    @provide(provides=IInbox)
    def inbox(
        self, data: InboxData, outbox: IOutbox, config: Runtime
    ) -> Inbox:
        return Inbox(data, outbox, config.transfer_seconds + 60)
