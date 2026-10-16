import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Track:
    title: str
    artists: tuple[str, ...]
    duration: float
    url: str = ""
    album: str | None = None
    cover_url: str | None = None


@dataclass(frozen=True)
class TrackCollection:
    title: str
    tracks: tuple[Track, ...]


@dataclass(frozen=True)
class Candidate:
    title: str
    artist: str
    duration: float
    url: str
    protected: bool = False


def words(value: str) -> set[str]:
    return set(
        re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold())
    )


VERSIONS = {
    "cover",
    "remix",
    "live",
    "karaoke",
    "instrumental",
    "nightcore",
    "slowed",
    "sped",
    "reverb",
    "acoustic",
}


def matching_tracks(
    track: Track, candidates: list[Candidate]
) -> list[Candidate]:
    target = words(track.title)
    versions = target & VERSIONS
    if not target or not track.artists or track.duration <= 0:
        raise ValueError("matching_track_unavailable")
    artists = [words(artist) for artist in track.artists]
    accepted = []
    for candidate in candidates:
        title = words(candidate.title)
        identity = title | words(candidate.artist)
        if (
            candidate.protected
            or candidate.duration <= 0
            or abs(candidate.duration - track.duration) > 3
            or title & VERSIONS != versions
            or not target <= title
            or not any(artist and artist <= identity for artist in artists)
        ):
            continue
        accepted.append(candidate)
    return accepted
