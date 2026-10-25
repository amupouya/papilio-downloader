from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from src.modules.discovery.domain.models import SearchPageModel


class SearchPageTable(SearchPageModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("previous_id", name="uq_search_successor"),
        Index("ix_search_cache", "owner_id", "query_key", "created_at"),
        Index("ix_search_expiry", "expires_at"),
    )
