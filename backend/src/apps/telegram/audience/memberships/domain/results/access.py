from dataclasses import dataclass

from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)


@dataclass(frozen=True, slots=True)
class PromotionMembership:
    missing: tuple[TelegramPromotionModel, ...] = ()
    unavailable: bool = False

    @property
    def allowed(self) -> bool:
        return not self.missing and not self.unavailable
