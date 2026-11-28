from dataclasses import dataclass, field

from src.apps.core.media.formats.domain.options import OutputFormat


@dataclass(frozen=True, slots=True)
class FormatOffer:
    url: str = field(repr=False)
    choices: tuple[OutputFormat, ...]
