from datetime import timedelta
from typing import ClassVar

from papilio.schemas.inputs import BaseDTO
from pydantic import AwareDatetime

from src.shared.enums.channels import DownloadChannel


class DownloadSourceRange(BaseDTO):
    range_limit: ClassVar[timedelta] = timedelta(days=90)

    from_at: AwareDatetime
    to_at: AwareDatetime
    channel: DownloadChannel | None = None
