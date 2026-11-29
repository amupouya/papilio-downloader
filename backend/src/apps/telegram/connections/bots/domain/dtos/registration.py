from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType

from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)


class BotRegistrationRequested(BaseDTO):
    id: IdType

    @classmethod
    def from_record(
        cls, record: BotRegistrationModel
    ) -> "BotRegistrationRequested":
        """Select the registration identity for the broker event."""
        return cls.model_construct(id=record.id)
