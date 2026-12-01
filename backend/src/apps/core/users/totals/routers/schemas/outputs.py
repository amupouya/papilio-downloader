"""Lifetime counters exposed to administrators."""

from papilio.schemas.outputs import BaseOutput


class UserTotalOutput(BaseOutput):
    profile_id: int
    download_count: int
    download_bytes: int
