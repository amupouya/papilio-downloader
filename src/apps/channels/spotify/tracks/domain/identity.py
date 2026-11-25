from unicodedata import normalize

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


def _identity(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split())


def same_duration(track: SpotifyTrack, seconds: float | None) -> bool:
    return seconds is not None and abs(seconds - track.duration_seconds) <= 3


def same_title(track: SpotifyTrack, title: str | None) -> bool:
    if title is None:
        return False
    name = _identity(track.title)
    credit = _identity(" & ".join(track.artists))
    expected = {name, f"{credit} - {name}"}
    candidate = _identity(title)
    if candidate in expected:
        return True
    for label in (
        "official audio",
        "official video",
        "official music video",
        "official lyric video",
        "official lyrics video",
        "original audio",
    ):
        candidate = candidate.removesuffix(f" ({label})").removesuffix(
            f" [{label}]"
        )
    return candidate in expected


def same_artist(track: SpotifyTrack, artist: str | None) -> bool:
    if artist is None:
        return False
    credit = _identity(artist).removesuffix(" - topic")
    if not track.artists:
        return False
    return credit in {
        _identity(track.artists[0]),
        _identity(" & ".join(track.artists)),
        _identity(", ".join(track.artists)),
    }
