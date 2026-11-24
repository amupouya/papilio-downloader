"""Profile fields observed in a Telegram start update."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, ValueType


class BotUserStart(BaseDTO):
    telegram_user_id: IdType
    first_name: ValueType
    last_name: ValueType | None = None
    username: ValueType | None = None
