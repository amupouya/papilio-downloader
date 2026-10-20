"""Translate extractor exceptions without exposing upstream messages."""


def failure_code(error: Exception) -> str:
    code = str(error)
    allowed = {
        "unsafe_url",
        "too_large",
        "login_required",
        "unsupported_source",
        "collection_unsupported",
        "incomplete_file",
        "source_unavailable",
        "matching_track_unavailable",
        "source_auth_unavailable",
        "spotify_unavailable",
        "music_source_unavailable",
        "transfer_failed",
        "incomplete_catalogue",
    }
    if code in allowed:
        return code
    text = code.lower()
    return (
        "unsafe_url"
        if "unsafe_url" in text
        else "login_required"
        if any(
            v in text
            for v in ("log in", "login", "sign in", "for the authentication")
        )
        else "source_unavailable"
    )
