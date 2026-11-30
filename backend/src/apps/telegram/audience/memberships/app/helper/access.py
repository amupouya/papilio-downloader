"""Resolve access from the membership observations."""

from src.apps.telegram.audience.memberships.domain.models.access import (
    PromotionMembership,
)


class PromotionAccess:
    @staticmethod
    def allowed(result: PromotionMembership) -> bool:
        return not result.missing and not result.unavailable
