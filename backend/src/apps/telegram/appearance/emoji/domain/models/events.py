"""Payloads and data for this capability."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType


class EmojiChangeRequested(BaseDTO):
    id: IdType
