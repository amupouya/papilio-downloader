from papilio.schemas.outputs import BaseOutput


class PromotionOutput(BaseOutput):
    id: int
    chat_id: int
    username: str
    title: str
    banner_url: str | None
    active: bool
