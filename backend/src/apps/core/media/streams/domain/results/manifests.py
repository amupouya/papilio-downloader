from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ByteRange:
    start: int
    length: int

    def __post_init__(self) -> None:
        if (
            self.start < 0
            or self.length <= 0
            or self.start + self.length > 2**63
        ):
            raise ValueError("invalid_byte_range")

    @property
    def end(self) -> int:
        return self.start + self.length - 1


@dataclass(frozen=True, slots=True)
class Segment:
    url: str = field(repr=False)
    byte_range: ByteRange | None = None


@dataclass(frozen=True, slots=True)
class StreamTrack:
    id: str
    segments: tuple[Segment, ...]
    media_type: str | None = None
    bandwidth: int | None = None
    adaptation_set: int | None = None
    resolution: int | None = None


@dataclass(frozen=True, slots=True)
class HLSRendition:
    url: str | None = field(repr=False)
    name: str | None
    language: str | None


@dataclass(frozen=True, slots=True)
class HLSVariant:
    url: str = field(repr=False)
    bandwidth: int
    audio: tuple[HLSRendition, ...] = ()
    resolution: int | None = None


@dataclass(frozen=True, slots=True)
class StreamManifest:
    tracks: tuple[StreamTrack, ...] = ()
    variants: tuple[HLSVariant, ...] = ()
