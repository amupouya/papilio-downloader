from datetime import timedelta
from enum import StrEnum

from papilio.schemas.inputs import BaseDTO
from pydantic import AwareDatetime

from src.shared.enums.channels import DownloadChannel


class StatsBucket(StrEnum):
    HOUR = "hour"
    DAY = "day"

    @property
    def range_limit(self) -> timedelta:
        return timedelta(days=7 if self is StatsBucket.HOUR else 90)


class DownloadStatsRange(BaseDTO):
    from_at: AwareDatetime
    to_at: AwareDatetime
    bucket: StatsBucket = StatsBucket.DAY
    channel: DownloadChannel | None = None
