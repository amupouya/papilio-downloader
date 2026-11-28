from papilio.schemas.outputs import BaseOutput

from src.shared.enums.channels import DownloadChannel

from .series import DownloadStatsTotalsOutput


class DownloadSourceStatsOutput(BaseOutput):
    channel: DownloadChannel | None
    totals: DownloadStatsTotalsOutput
