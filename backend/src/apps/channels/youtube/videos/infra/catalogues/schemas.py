from typing import Literal

from pydantic import Field, FiniteFloat, OnErrorOmit, PositiveInt

from src.shared.infra.media.schemas import ExtractedFacts


class NativeTrack(ExtractedFacts):
    url: str | None = Field(default=None, repr=False)
    ext: Literal["mp4", "m4a"]
    protocol: Literal["https", "https+https"]
    vcodec: str
    acodec: str
    filesize: PositiveInt | None = None
    http_headers: dict[str, str] = Field(default_factory=dict, repr=False)


class ReadyVideo(NativeTrack):
    title: str
    duration: FiniteFloat = Field(gt=0)
    kind: Literal["video"] = Field("video", alias="_type")
    live_status: str | None = None
    has_drm: bool | str | None = None
    thumbnail: str | None = Field(default=None, repr=False)
    requested_formats: tuple[NativeTrack, NativeTrack] | None = None
    available_formats: tuple[OnErrorOmit[NativeTrack], ...] = ()
