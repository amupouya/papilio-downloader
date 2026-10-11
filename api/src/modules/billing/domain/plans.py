"""Product quota sizes; pricing requires separate administrator input."""

from enum import StrEnum


class PlanCode(StrEnum):
    FREE = "free"
    PRO = "pro"
    PLUS = "plus"
    VIP = "vip"


def quota_bytes(plan: PlanCode) -> int:
    """Return the total period allowance in decimal bytes, not an add-on."""
    if not isinstance(plan, PlanCode):
        raise ValueError("Unknown subscription plan")
    gigabytes = {
        PlanCode.FREE: 5,
        PlanCode.PRO: 20,
        PlanCode.PLUS: 50,
        PlanCode.VIP: 100,
    }
    return gigabytes[plan] * 1_000_000_000
