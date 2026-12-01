from dishka import Provider, Scope, provide

from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    IMembershipEvents,
    IMembershipGateway,
    IMembershipRecords,
    ITelegramMembershipHistory,
    ITelegramMemberships,
    ITelegramMembershipUpdates,
)
from src.apps.telegram.audience.memberships.app.services.access import (
    TelegramMemberships,
)
from src.apps.telegram.audience.memberships.app.services.history import (
    TelegramMembershipHistory,
)
from src.apps.telegram.audience.memberships.app.services.refresh import (
    MembershipRefresh,
)
from src.apps.telegram.audience.memberships.app.services.updates import (
    TelegramMembershipUpdates,
)
from src.apps.telegram.audience.memberships.app.services.verification import (
    MembershipRecords,
)
from src.apps.telegram.audience.memberships.infra.aiogram.membership import (
    TelegramMembershipGateway,
)

from .infra.pg.repositories.events import (
    MembershipEventRepository,
)
from .infra.pg.repositories.observations import (
    MembershipRepository,
)


class TelegramMembershipProvider(Provider):
    scope = Scope.REQUEST

    snapshots = provide(MembershipRepository, provides=IMembershipRecords)
    events = provide(MembershipEventRepository, provides=IMembershipEvents)
    records = provide(MembershipRecords)
    refresh = provide(MembershipRefresh)
    membership = provide(TelegramMemberships, provides=ITelegramMemberships)
    updates = provide(
        TelegramMembershipUpdates, provides=ITelegramMembershipUpdates
    )
    history = provide(
        TelegramMembershipHistory, provides=ITelegramMembershipHistory
    )
    gateway = provide(
        TelegramMembershipGateway, provides=IMembershipGateway, scope=Scope.APP
    )
