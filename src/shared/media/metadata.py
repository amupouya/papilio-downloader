from dataclasses import dataclass

type DisplayCount = int | str


@dataclass(frozen=True, slots=True)
class MediaMetadata:
    source_id: str | None = None
    description: str | None = None
    author: str | None = None
    author_id: str | None = None
    album: str | None = None
    published_at: str | None = None
    width: int | None = None
    height: int | None = None
    views: DisplayCount | None = None
    likes: DisplayCount | None = None
    comments: DisplayCount | None = None
    reposts: DisplayCount | None = None
    downloads: DisplayCount | None = None
    saves: DisplayCount | None = None
    dislikes: DisplayCount | None = None
    channel: str | None = None
    license: str | None = None
    language: str | None = None
    availability: str | None = None
    tags: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    artists: tuple[str, ...] = ()
