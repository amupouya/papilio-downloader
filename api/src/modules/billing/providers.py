from dishka import Provider, Scope, provide

from src.modules.billing.app.quotas import QuotaCommands
from src.modules.billing.app.tips import TipCommands
from src.modules.billing.infra.gateway import TelegramLedgerRecovery
from src.modules.billing.infra.mysql import (
    BucketRepository,
    ReservationRepository,
    SubscriberRepository,
)
from src.modules.billing.infra.tips import (
    PaymentSupportRepository,
    TipRefundRepository,
    TipRepository,
)
from src.modules.billing.interfaces import (
    Buckets,
    PaymentSupport,
    Quotas,
    Reservations,
    StarRecovery,
    Subscribers,
    TipRefunds,
    Tips,
)
from src.modules.billing.tasks.schedulers import ReconcileStars


class BillingProvider(Provider):
    scope = Scope.REQUEST
    subscribers = provide(SubscriberRepository, provides=Subscribers)
    buckets = provide(BucketRepository, provides=Buckets)
    reservations = provide(ReservationRepository, provides=Reservations)
    quotas = provide(QuotaCommands, provides=Quotas)

    tips = provide(TipRepository, provides=Tips)
    payment_support = provide(
        PaymentSupportRepository, provides=PaymentSupport
    )
    tip_commands = provide(TipCommands)

    tip_refunds = provide(TipRefundRepository, provides=TipRefunds)

    star_recovery = provide(TelegramLedgerRecovery, provides=StarRecovery)
    reconcile_stars = provide(ReconcileStars)
