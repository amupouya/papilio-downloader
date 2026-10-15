from enum import IntEnum, StrEnum

from pydantic import BaseModel


class MediaMode(StrEnum):
    AUTO = "auto"
    AUDIO = "audio"
    VIDEO = "video"


class QualityCeiling(IntEnum):
    LOW = 360
    STANDARD = 480
    HD = 720
    FULL_HD = 1080


class PreferenceUpdate(BaseModel):
    mode: MediaMode = MediaMode.AUTO
    max_height: QualityCeiling | None = None


class PreferenceView(PreferenceUpdate):
    configured: bool = False


class PreferenceModeUpdate(BaseModel):
    mode: MediaMode


class PreferenceQualityUpdate(BaseModel):
    max_height: QualityCeiling | None
