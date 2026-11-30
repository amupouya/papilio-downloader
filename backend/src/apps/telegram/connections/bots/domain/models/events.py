"""Payloads and data for this capability."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType


class BotRegistrationRequested(BaseDTO):
    id: IdType
