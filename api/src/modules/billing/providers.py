from dishka import Provider, Scope, provide

from src.modules.billing.app.quotas import QuotaCommands
from src.modules.billing.infra.mysql import (
    BucketRepository,
    ReservationRepository,
    SubscriberRepository,
)
from src.modules.billing.interfaces import (
    Buckets,
    Quotas,
    Reservations,
    Subscribers,
)


class BillingProvider(Provider):
    scope = Scope.REQUEST
    subscribers = provide(SubscriberRepository, provides=Subscribers)
    buckets = provide(BucketRepository, provides=Buckets)
    reservations = provide(ReservationRepository, provides=Reservations)
    quotas = provide(QuotaCommands, provides=Quotas)
