"""Paging and filter choices for administrative collections."""

from collections.abc import Iterable
from enum import StrEnum
from typing import Literal

from papilio.api.responses.meta import FilterMeta, PagerMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field


class FilterOption(BaseOutput):
    id: str | bool
    label: str


class ChoiceFilter(FilterMeta[FilterOption]):
    key: str
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.RADIO

    @classmethod
    def enum(
        cls, key: str, title: str, choices: Iterable[StrEnum]
    ) -> "ChoiceFilter":
        """Describe the discrete values accepted by a scalar enum filter."""
        options = [
            FilterOption(
                id=choice.value,
                label=choice.value.replace("_", " ").capitalize(),
            )
            for choice in choices
        ]
        return cls(key=key, title=title, options=options)

    @classmethod
    def boolean(cls, key: str, title: str) -> "ChoiceFilter":
        """Describe both explicit values accepted by a boolean filter."""
        return cls(
            key=key,
            title=title,
            options=[
                FilterOption(id=True, label="Yes"),
                FilterOption(id=False, label="No"),
            ],
        )


class InputFilter(BaseOutput):
    key: str
    title: str
    type: Literal["text", "number", "datetime"]


class LookupFilter(BaseOutput):
    key: str
    title: str
    type: Literal["lookup"] = "lookup"
    endpoint: str
    value_key: str = "id"
    label_key: str = "title"


type ListFilter = ChoiceFilter | InputFilter | LookupFilter


class ListMeta(BaseOutput):
    pager: PagerMeta
    filters: list[ListFilter]
