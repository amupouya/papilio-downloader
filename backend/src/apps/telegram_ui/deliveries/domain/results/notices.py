from collections.abc import Mapping
from dataclasses import dataclass

from src.apps.telegram.appearance.buttons.domain.results.appearance import (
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

    @classmethod
    def from_texts(
        cls, seconds: int, texts: Mapping[str, str]
    ) -> "FileExpiry":
        """Prepare the per-file save notice in the bot's configured copy."""
        text = texts.get("ph_expiry_notice", "")
        return cls(seconds, text.replace("{seconds}", str(seconds)))


@dataclass(frozen=True, slots=True)
class DeliveryNotices:
    complete: str | None = None
    partial: str | None = None
    failed: str | None = None
    cover: str | None = None

    @classmethod
    def from_content(
        cls, texts: Mapping[str, str], images: Mapping[str, str]
    ) -> "DeliveryNotices":
        return cls(
            complete=texts.get("transfer_complete"),
            partial=texts.get("transfer_partial"),
            failed=texts.get("transfer_failed"),
            cover=images.get("complete"),
        )
