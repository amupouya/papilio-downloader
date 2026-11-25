from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SearchCursor:
    url: str = field(repr=False)
    client_id: str = field(repr=False)
