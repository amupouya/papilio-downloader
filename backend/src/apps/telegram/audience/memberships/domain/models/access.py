from dataclasses import dataclass

from src.apps.telegram.audience.promotions.domain.models.db import (
    TelegramPromotionModel,
)


@dataclass(frozen=True, slots=True)
class PromotionMembership:
    missing: tuple[TelegramPromotionModel, ...] = ()
    unavailable: bool = False
