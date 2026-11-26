from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SearchCursor:
    bookmark: str = field(repr=False)
    query: str = field(repr=False)
