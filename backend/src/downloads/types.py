from typing import NotRequired, TypedDict


class JobItem(TypedDict):
    position: int
    file_id: NotRequired[int]
    reason: NotRequired[str]
    channel: NotRequired[str]
