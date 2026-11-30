from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramContentModel,
)

from .dtos.snapshots import TelegramContentDefaults, TelegramContentSnapshot
from .locales import merge_copy


def effective_content(
    defaults: TelegramContentDefaults | None,
    record: TelegramContentModel | None,
) -> TelegramContentSnapshot:
    """Apply a bot's overrides, keeping plain and Markdown copy exclusive."""
    texts = merge_copy(
        defaults.texts if defaults is not None else {},
        record.texts if record is not None else {},
    )
    return TelegramContentSnapshot(
        texts=texts,
        images=record.images if record is not None else {},
        buttons=defaults.buttons if defaults is not None else {},
    )
