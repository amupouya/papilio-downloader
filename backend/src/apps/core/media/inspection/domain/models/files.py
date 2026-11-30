from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MediaFile:
    name: str
    mime_type: str
    resolution: int | None = None
