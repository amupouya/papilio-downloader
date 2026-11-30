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

    @property
    def video(self) -> MediaTrack | None:
        selected = None
        for track in self.tracks:
            if track.kind == "video" and not track.attached_picture:
                selected = track
                break
        return selected

    @property
    def audio(self) -> MediaTrack | None:
        selected = None
        for track in self.tracks:
            if track.kind == "audio":
                selected = track
                break
        return selected
