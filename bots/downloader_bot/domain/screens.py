from dataclasses import dataclass
from typing import Literal

from downloader_contracts.api import SourceReport


@dataclass(frozen=True)
class Button:
    text: str
    action: str
    style: Literal["primary", "success", "danger"] | None = None
    url: str | None = None


@dataclass(frozen=True)
class Screen:
    text: str
    buttons: tuple[tuple[Button, ...], ...] = ()
    artwork: Literal["welcome", "download", "complete", "header"] | None = None
    report: SourceReport | None = None
