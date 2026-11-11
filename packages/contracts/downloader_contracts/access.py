from typing import Literal

from pydantic import BaseModel

DOWNLOAD_CHANNEL = "@porteghal_net"


class DownloadAccessView(BaseModel):
    channel: Literal["@porteghal_net"] | None = None
    status: Literal[
        "not_required", "member", "nonmember", "unavailable", "ineligible"
    ]
