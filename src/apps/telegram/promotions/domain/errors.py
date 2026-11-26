from papilio.errors.base import APPException
from papilio.errors.outputs import BaseErrorOut


class PromotionChannelError(APPException[BaseErrorOut]):
    def as_schema(self) -> BaseErrorOut:
        return BaseErrorOut(
            message=self.message, message_code=self.message_code
        )
