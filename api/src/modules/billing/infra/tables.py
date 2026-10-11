from papilio.infra.db.table import BaseTable
from sqlalchemy import CheckConstraint, UniqueConstraint

from src.modules.billing.domain.models import (
    QuotaBucketModel,
    QuotaReservationModel,
    SubscriberModel,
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
