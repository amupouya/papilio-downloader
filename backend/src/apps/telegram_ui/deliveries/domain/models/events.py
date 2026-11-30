"""Payloads and data for this capability."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from papilio.types.constants import INT64_MAX
from pydantic import AwareDatetime, Field


class TelegramMessageExpiry(BaseDTO):
    bot_id: IdType
    chat_id: Annotated[int, Field(ge=-INT64_MAX, le=INT64_MAX)]
    message_id: IdType
    sent_at: AwareDatetime
