from typing import Self

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType

from src.apps.telegram.appearance.emoji.domain.models.changes import (
    TelegramEmojiChangeModel,
)


class EmojiChangeRequested(BaseDTO):
    id: IdType

    @classmethod
    def from_record(cls, record: TelegramEmojiChangeModel) -> Self:
        """Publish only the persisted change identity."""
        return cls.model_construct(id=record.id)
