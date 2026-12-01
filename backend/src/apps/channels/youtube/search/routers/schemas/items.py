from papilio.schemas.outputs import BaseOutput


class SearchItemOutput(BaseOutput):
    video_id: str
    title: str
    thumbnail_url: str | None
    duration_seconds: int | None
    is_short: bool
