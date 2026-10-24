"""Bounded output profiles; these are ceilings, not source-quality claims."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class DownloadProfile(StrEnum):
    AUTO = "auto"
    VIDEO_360 = "v360"
    VIDEO_480 = "v480"
    VIDEO_720 = "v720"
    VIDEO_1080 = "v1080"
    AUDIO_128 = "a128"
    AUDIO_192 = "a192"
    AUDIO_320 = "a320"

    @property
    def audio_only(self) -> bool:
        return self.value.startswith("a") and self != self.AUTO

    @property
    def max_height(self) -> int:
        return int(self.value[1:]) if self.value.startswith("v") else 480

    @property
    def audio_kbps(self) -> int:
        return int(self.value[1:]) if self.audio_only else 192


class MediaOptionsRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class MediaOptions(BaseModel):
    kind: Literal["audio", "image", "video", "unknown"]
    profiles: list[DownloadProfile]
    recommended: DownloadProfile
