from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, model_validator


class ReminderPolicy(BaseModel):
    enabled: bool = False
    channel: str | None = Field(
        default=None, pattern=r"^@[A-Za-z][A-Za-z0-9_]{4,31}$"
    )
    timezone: str = "Asia/Tehran"
    hour: int = Field(default=21, ge=0, le=23)
    weekly_weekday: int = Field(default=4, ge=0, le=6)
    batch_size: int = Field(default=1000, ge=1, le=1000)
    batch_pause_seconds: int = Field(default=60, ge=10, le=3600)
    per_tick: int = Field(default=10, ge=1, le=20)
    send_interval_seconds: float = Field(default=0.5, ge=0.25, le=5)

    @model_validator(mode="after")
    def valid_schedule(self):
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Unknown reminder timezone") from None
        if self.enabled and self.channel is None:
            raise ValueError("Enabled reminders require a channel")
        return self


class ReminderPreference(BaseModel):
    enabled: bool = True


class MembershipRequest(BaseModel):
    owner_id: int = Field(gt=0)
    channel: str = Field(pattern=r"^@[A-Za-z][A-Za-z0-9_]{4,31}$")


class MembershipResult(BaseModel):
    status: Literal["member", "nonmember", "unavailable", "ineligible"]


class ReminderRequest(MembershipRequest):
    kind: Literal["channel", "support"]


class ReminderResult(BaseModel):
    outcome: Literal["sent", "skipped", "failed", "unknown", "retry"]
    receipt: int | None = Field(default=None, gt=0)
    retry_after: int = Field(default=60, ge=1, le=86400)
    blocked: bool = False
