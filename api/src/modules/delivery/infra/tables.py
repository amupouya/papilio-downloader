from papilio.infra.db.table import BaseTable
from sqlalchemy import ForeignKeyConstraint, UniqueConstraint

from src.modules.delivery.domain.models import DeliveryItemModel


class DeliveryItemTable(DeliveryItemModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_id"], ["tbl_download_jobs.id"], name="fk_delivery_item_job"
        ),
        UniqueConstraint("job_id", "item_index", name="uq_delivery_item"),
        UniqueConstraint("owner_id", "receipt", name="uq_delivery_receipt"),
    )
