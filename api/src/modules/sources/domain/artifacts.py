from dataclasses import dataclass, field

from pydantic import SecretBytes


@dataclass(frozen=True)
class SourceFile:
    bytes: int
    filename: str
    source_url: str | None = None
    renewed_cookies: SecretBytes | None = field(
        default=None, repr=False, compare=False
    )
