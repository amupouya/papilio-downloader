from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from downloader_contracts.reminders import ReminderPolicy


def due_campaigns(policy: ReminderPolicy, now: datetime):
    zone = ZoneInfo(policy.timezone)
    local = (
        now.replace(tzinfo=UTC).astimezone(zone)
        if now.tzinfo is None
        else now.astimezone(zone)
    )
    if not policy.enabled or not policy.channel or local.hour < policy.hour:
        return []
    deadline = (
        datetime.combine(local.date() + timedelta(days=1), time(9), zone)
        .astimezone(UTC)
        .replace(tzinfo=None)
    )
    kinds = ["channel"]
    if local.weekday() == policy.weekly_weekday:
        kinds.append("support")
    return [
        (f"{kind}:{local.date().isoformat()}", kind, local.date(), deadline)
        for kind in kinds
    ]


def recovered_status(status: str) -> str:
    return "unknown" if status == "sending" else "queued"
