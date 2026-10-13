from papilio.infra.db.table import BaseTable

from src.modules.messaging.inbox.domain.models import InboxModel


class InboxTable(InboxModel, BaseTable, table=True):
    pass
