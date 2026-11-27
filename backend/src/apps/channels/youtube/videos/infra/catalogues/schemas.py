from typing import Literal

from pydantic import Field, FiniteFloat, PositiveInt

from src.shared.infra.media.schemas import ExtractedFacts


class ReadyVideo(ExtractedFacts):
    title: str
    duration: FiniteFloat = Field(gt=0)
    url: str = Field(repr=False)
    kind: Literal["video"] = Field("video", alias="_type")
    ext: Literal["mp4"]
    protocol: Literal["https"]
    vcodec: str
    acodec: str
    filesize: PositiveInt | None = None
    live_status: str | None = None
    has_drm: bool | str | None = None
    thumbnail: str | None = Field(default=None, repr=False)
    http_headers: dict[str, str] = Field(default_factory=dict, repr=False)
