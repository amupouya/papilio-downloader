from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LinkAddress:
    url: str = field(repr=False)
    host: str
    parts: tuple[str, ...] = field(repr=False)
    query: tuple[tuple[str, str], ...] = field(repr=False)
