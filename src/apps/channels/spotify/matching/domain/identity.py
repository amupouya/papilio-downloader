from unicodedata import normalize

from src.apps.channels.spotify.catalogue.domain.results.tracks import (
    SpotifyTrack,
)


def _identity(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split())


def same_duration(track: SpotifyTrack, seconds: float | None) -> bool:
    return seconds is not None and abs(seconds - track.duration_seconds) <= 3


def same_title(track: SpotifyTrack, title: str | None) -> bool:
    if title is None:
        return False
    expected = _identity(track.title)
    credit = _identity(" & ".join(track.artists))
    return _identity(title) in {expected, f"{credit} - {expected}"}


def same_artist(track: SpotifyTrack, artist: str | None) -> bool:
    if artist is None:
        return False
    credit = _identity(artist).removesuffix(" - topic")
    return credit == _identity(" & ".join(track.artists))
