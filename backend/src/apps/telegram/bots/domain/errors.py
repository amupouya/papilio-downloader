from papilio.errors.base import APPException
from papilio.errors.outputs import BaseErrorOut


class TelegramAccountError(APPException[BaseErrorOut]):
    def as_schema(self) -> BaseErrorOut:
        return BaseErrorOut(
            message=self.message, message_code=self.message_code
        )
