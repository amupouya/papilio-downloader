from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class MiniAppSessionOutput(BaseOutput):
    token: str
    expires_at: datetime


class MiniAppSearchOutput(BaseOutput):
    title: str
    url: str
    artist: str | None
    duration_seconds: float | None


class MiniAppPromotionOutput(BaseOutput):
    title: str
    url: str
    banner_url: str | None


class MiniAppMembershipOutput(BaseOutput):
    allowed: bool
    missing: tuple[MiniAppPromotionOutput, ...]
    unavailable: bool


class MiniAppAdmissionOutput(BaseOutput):
    id: int | None = None
    accepted: int = 0
    rejected: int = 0
    membership: MiniAppMembershipOutput | None = None


class MiniAppDeliveryOutput(BaseOutput):
    status: DeliveryStatus
    ready: int
    total: int
    job_ids: tuple[int, ...]
