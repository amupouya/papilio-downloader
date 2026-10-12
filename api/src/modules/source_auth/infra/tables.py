from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.source_auth.domain.models import SourceAccountModel


class SourceAccountTable(SourceAccountModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("provider", "alias", name="uq_source_account"),
        Index("ix_source_account_check", "status", "next_check_at"),
    )
