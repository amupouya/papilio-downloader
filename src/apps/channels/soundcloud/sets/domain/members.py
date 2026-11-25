from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class SoundCloudMember:
    id: str
    url: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class SoundCloudSet:
    title: str
    members: tuple[SoundCloudMember, ...]
