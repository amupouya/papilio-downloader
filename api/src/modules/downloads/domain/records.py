from dataclasses import dataclass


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


class Rejected(ValueError):
    """A stable product error code, without source URLs or secrets."""
