from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MediaTrack:
    kind: str
    codec: str | None
    width: int | None
    height: int | None
    bit_rate: int | None
    duration: float | None
    attached_picture: bool


@dataclass(frozen=True, slots=True)
class MediaInspection:
    tracks: tuple[MediaTrack, ...]
    duration: float | None
