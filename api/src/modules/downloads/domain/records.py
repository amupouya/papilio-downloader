from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlaylistInput:
    id: str
    title: str
    revision: int
    urls: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class JobRecord:
    id: str
    owner_id: int
    url: str
    status: str
    bytes: int = 0
    filename: str = "download.dat"
    error: str | None = None
    token: str | None = None
    cancel_requested: bool = False
    status_message_id: int | None = None
    progress_percent: int | None = None
    progress_basis: str | None = None
    completed_items: int = 0
    sent_items: int = 0
    total_items: int | None = None
    source_url: str | None = None
    playlist: PlaylistInput | None = None
    receipt: int | None = None
    parent_id: str | None = None
    parent_position: int | None = None
    media: dict | None = None
    profile: str = "auto"
    collection_kind: str | None = None
    pipeline: bool = False
    telegram_ready: bool = False
    prepare_event_id: str | None = None
    waiting_for: str | None = None

    @property
    def is_collection(self) -> bool:
        return self.playlist is not None


class Rejected(ValueError):
    """A stable product error code, without source URLs or secrets."""


@dataclass(frozen=True, slots=True)
class AdmissionLoad:
    total: int
    owner: int
