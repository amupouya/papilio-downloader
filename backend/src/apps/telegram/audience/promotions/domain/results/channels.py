from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PromotionChannel:
    """Public channel information resolved using the selected bot."""

    chat_id: int
    username: str
    title: str
