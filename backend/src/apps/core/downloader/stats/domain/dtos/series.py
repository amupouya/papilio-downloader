from papilio.schemas.inputs import BaseDTO
from pydantic import AwareDatetime

from src.apps.core.downloader.stats.domain.enums.bucket import StatsBucket
from src.shared.enums.channels import DownloadChannel


class DownloadStatsRange(BaseDTO):
    from_at: AwareDatetime
    to_at: AwareDatetime
    bucket: StatsBucket = StatsBucket.DAY
    channel: DownloadChannel | None = None
