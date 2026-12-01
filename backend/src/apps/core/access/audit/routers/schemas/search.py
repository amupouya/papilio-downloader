"""Variant-style metadata for audit history search."""

from datetime import timedelta
from typing import Annotated, Literal, Self

from papilio.api.responses.meta import FilterMeta, PagerMeta, SortMeta
from papilio.schemas.outputs import BaseOutput
from papilio.schemas.results import PagedType
from papilio.types.enums import FilterType
from pydantic import Field

from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.enums.sorts import AuditSortBy
from src.apps.core.access.audit.domain.models.db import AuditModel
from src.apps.core.access.audit.domain.models.filters import AuditOptions


class OptionOutput(BaseOutput):
    id: AuditAction
    label: str
    count: int


class ActionOutput(FilterMeta[OptionOutput]):
    key: Literal["action"] = "action"
    title: str | None = "عملیات"
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class TimeOutput(BaseOutput):
    key: Literal["created_at"] = "created_at"
    title: str = "زمان ثبت"
    type: Literal[FilterType.SLIDER] = FilterType.SLIDER
    minimum: float | None
    maximum: float | None


type FilterOutput = Annotated[
    ActionOutput | TimeOutput, Field(discriminator="key")
]


class AuditMeta(BaseOutput):
    pager: PagerMeta
    filters: list[FilterOutput]
    sorts: SortMeta

    @classmethod
    def from_search(
        cls,
        query: AuditSearch,
        page: PagedType[AuditModel],
        options: AuditOptions,
    ) -> Self:
        """Build paging, counted choices and the exclusive UTC time bound."""
        upper = (
            options.last + timedelta(microseconds=1)
            if options.last is not None
            else None
        )
        return cls(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[
                ActionOutput(
                    options=[
                        OptionOutput(id=action, label=action.fa, count=count)
                        for action, count in options.actions.items()
                    ],
                ),
                TimeOutput(
                    minimum=(
                        options.first.timestamp()
                        if options.first is not None
                        else None
                    ),
                    maximum=upper.timestamp() if upper is not None else None,
                ),
            ],
            sorts=SortMeta.of(AuditSortBy),
        )
