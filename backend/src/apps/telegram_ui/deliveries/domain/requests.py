from dataclasses import dataclass
from typing import Literal

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import AwareDatetime


@dataclass(frozen=True, slots=True)
class DeliveryRequestKey:
    source: Literal["update", "mini_app"]
    value: int


class TelegramMessageExpiry(BaseDTO):
    bot_id: IdType
    chat_id: IdType
    message_id: IdType
    sent_at: AwareDatetime
