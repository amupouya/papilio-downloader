"""Validated filters for the panel's audit history."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, PageType, PerPageType, ValueType
from papilio.types.enums import SortOrder
from pydantic import AwareDatetime, Field

from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.enums.sorts import AuditSortBy


class AuditSearch(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    q: ValueType | None = None
    actor_id: list[IdType] | None = Field(
        default=None, min_length=1, max_length=100
    )
    action: list[AuditAction] | None = Field(
        default=None, min_length=1, max_length=100
    )
    since: AwareDatetime | None = None
    until: AwareDatetime | None = None
    sort_by: AuditSortBy = AuditSortBy.CREATED_AT
    sort_order: SortOrder = SortOrder.DESC
