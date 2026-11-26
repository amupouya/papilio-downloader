from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LinkAddress:
    url: str = field(repr=False)
    host: str
    parts: tuple[str, ...] = field(repr=False)
    query: tuple[tuple[str, str], ...] = field(repr=False)

    def parameter(self, name: str) -> str | None:
        values = [value for key, value in self.query if name == key]
        return values[0] if len(values) == 1 else None
