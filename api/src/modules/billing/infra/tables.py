from papilio.infra.db.table import BaseTable
from sqlalchemy import CheckConstraint, UniqueConstraint

from src.modules.billing.domain.models import (
    QuotaBucketModel,
    QuotaReservationModel,
    SubscriberModel,
)
from src.modules.billing.domain.tips import (
    PaymentSupportModel,
    TipGuardModel,
    TipModel,
    TipRefundModel,
)


class SubscriberTable(SubscriberModel, BaseTable, table=True):
    pass


class QuotaBucketTable(QuotaBucketModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("owner_id", "period_number", name="uq_quota_period"),
        CheckConstraint(
            "consumed >= 0 AND reserved >= 0 "
            "AND consumed + reserved <= limit_bytes",
            name="ck_quota_balance",
        ),
    )


class QuotaReservationTable(QuotaReservationModel, BaseTable, table=True):
    __table_args__ = (
        CheckConstraint(
            "amount > 0 AND consumed >= 0 AND consumed <= amount",
            name="ck_reservation_amount",
        ),
    )


class TipGuardTable(TipGuardModel, BaseTable, table=True):
    pass


class TipTable(TipModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("owner_id", "request_key", name="uq_tip_request"),
        UniqueConstraint("charge_id", name="uq_tip_charge"),
        CheckConstraint(
            "amount >= 1 AND amount <= 10000", name="ck_tip_amount"
        ),
    )


class PaymentSupportTable(PaymentSupportModel, BaseTable, table=True):
    pass


class TipRefundTable(TipRefundModel, BaseTable, table=True):
    pass
