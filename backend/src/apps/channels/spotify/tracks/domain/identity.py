from unicodedata import normalize

from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack


def _identity(text: str) -> str:
    return " ".join(normalize("NFKC", text).casefold().split())


def same_duration(track: SpotifyTrack, seconds: float | None) -> bool:
    return seconds is not None and abs(seconds - track.duration_seconds) <= 3


def same_title(track: SpotifyTrack, title: str | None) -> bool:
    if title is None:
        result = False
    else:
        name = _identity(track.title)
        credit = _identity(" & ".join(track.artists))
        expected = {name, f"{credit} - {name}"}
        candidate = _identity(title)
        if candidate in expected:
            result = True
        else:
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
            result = candidate in expected
    return result


def same_artist(
    track: SpotifyTrack, artist: str | None, *, credits: tuple[str, ...] = ()
) -> bool:
    result = False
    if track.artists:
        lead = _identity(track.artists[0])
        if artist:
            credit = _identity(artist).removesuffix(" - topic")
            result = credit in {
                lead,
                _identity(" & ".join(track.artists)),
                _identity(", ".join(track.artists)),
            }
        if not result and credits and _identity(credits[0]) == lead:
            expected = {_identity(name) for name in track.artists}
            result = expected.issubset(_identity(name) for name in credits)
    return result
