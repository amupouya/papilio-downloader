from .dtos.snapshots import TelegramContentDefaults, TelegramContentSnapshot
from .models.records import TelegramContentModel


def effective_content(
    defaults: TelegramContentDefaults | None,
    record: TelegramContentModel | None,
) -> TelegramContentSnapshot:
    """Apply a bot's overrides, keeping plain and Markdown copy exclusive."""
    texts = defaults.texts.copy() if defaults is not None else {}
    images = {}
    if record is not None:
        for key in ("welcome", "help"):
            if key in record.texts:
                texts.pop(key + "_markdown", None)
            if key + "_markdown" in record.texts:
                texts.pop(key, None)
        texts.update(record.texts)
        images = record.images
    return TelegramContentSnapshot(
        texts=texts,
        images=images,
        buttons=defaults.buttons if defaults is not None else {},
    )
