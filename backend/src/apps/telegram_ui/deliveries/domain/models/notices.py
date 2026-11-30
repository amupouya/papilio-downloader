from dataclasses import dataclass

from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)


@dataclass(frozen=True, slots=True)
class SavedFileAction:
    label: str
    appearance: TelegramButtonAppearance


@dataclass(frozen=True, slots=True)
class FileExpiry:
    seconds: int
    notice: str


@dataclass(frozen=True, slots=True)
class DeliveryNotices:
    complete: str | None = None
    partial: str | None = None
    failed: str | None = None
    cover: str | None = None
