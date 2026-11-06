"""Translate extractor exceptions without exposing upstream messages."""

import logging
import re
from uuid import UUID

_REASONS = {
    "http_error",
    "unsupported",
    "authentication",
    "unsafe_url",
    "tls_fingerprint",
    "timeout",
    "unknown",
}


def failure_diagnostic(error: Exception) -> dict:
    """Reduce wrapped errors to bounded, non-identifying data."""
    pending = [error]
    seen: set[int] = set()
    status = None
    reason = "unknown"
    while pending and len(seen) < 12:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        text = str(current).lower()
        if "unsafe_url" in text:
            return {"reason": "unsafe_url"}
        value = getattr(current, "status", getattr(current, "code", None))
        if type(value) is int and 400 <= value <= 599:
            status = value
        elif match := re.search(r"\bhttp error\s+([45]\d\d)\b", text):
            status = int(match[1])
        if "unsupported url:" in text:
            reason = "unsupported"
        elif "tls fingerprint" in text:
            reason = "tls_fingerprint"
        elif failure_code(current) == "login_required":
            reason = "authentication"
        elif isinstance(current, TimeoutError):
            reason = "timeout"
        for name in ("__cause__", "__context__", "cause"):
            nested = getattr(current, name, None)
            if isinstance(nested, Exception):
                pending.append(nested)
        info = getattr(current, "exc_info", None)
        if isinstance(info, tuple) and len(info) > 1:
            if isinstance(info[1], Exception):
                pending.append(info[1])
    return (
        {"reason": "http_error", "http_status": status}
        if status is not None
        else {"reason": reason}
    )


def log_source_diagnostic(job_id: str, stage: str, details: object) -> None:
    """Never forward URLs, upstream text, headers, cookies or extra fields."""
    if stage not in {"direct_response", "direct_handoff", "extractor"}:
        return
    try:
        job = str(UUID(job_id))
    except ValueError:
        return
    values = details if isinstance(details, dict) else {}
    reason = values.get("reason")
    if not isinstance(reason, str) or reason not in _REASONS:
        reason = "unknown"
    status = values.get("http_status")
    if type(status) is not int or not 400 <= status <= 599:
        status = None
    logging.getLogger(__name__).warning(
        "source_diagnostic job=%s stage=%s reason=%s http_status=%s",
        job,
        stage,
        reason,
        status,
    )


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
