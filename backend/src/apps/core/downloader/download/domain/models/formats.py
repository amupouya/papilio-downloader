from dataclasses import dataclass
from typing import Literal

from src.apps.core.media.formats.domain.enums.format import OutputFormat


@dataclass(frozen=True, slots=True)
class DownloadFormatInspection:
    choices: tuple[OutputFormat, ...] = (OutputFormat.ORIGINAL,)
    resolutions: tuple[int, ...] = ()
    status: Literal["available", "undisclosed", "unavailable"] = "undisclosed"
