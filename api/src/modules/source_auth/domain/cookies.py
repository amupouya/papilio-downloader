from dataclasses import dataclass, field
from datetime import datetime, timezone

from src.modules.source_auth.domain.records import SessionFailure


@dataclass(frozen=True)
class CookieEntry:
    domain: str
    include_subdomains: bool
    path: str
    secure: bool
    expires: int
    name: str
    value: str = field(repr=False)
    http_only: bool


@dataclass(frozen=True)
class CookieExport:
    data: bytes = field(repr=False)
    entries: tuple[CookieEntry, ...]
    expires_at: datetime | None


def parse_export(data: bytes, max_bytes: int, now: datetime) -> CookieExport:
    if not 0 < len(data) <= max_bytes:
        raise SessionFailure("invalid_cookie_export")
    try:
        text = data.decode("utf-8")
        if not text.startswith(
            ("# Netscape HTTP Cookie File", "# HTTP Cookie File")
        ):
            raise ValueError
        entries = []
        lines = ["# Netscape HTTP Cookie File"]
        for line in text.splitlines():
            http_only = line.startswith("#HttpOnly_")
            if http_only:
                line = line[len("#HttpOnly_") :]
            elif line.startswith("#") or not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) != 7:
                raise ValueError
            domain, subs, path, secure, expires, name, value = parts
            host = domain.lstrip(".").lower()
            if host != "youtube.com" and not host.endswith(".youtube.com"):
                continue
            expiry = int(expires or "0")
            if (
                expiry
                and expiry <= now.replace(tzinfo=timezone.utc).timestamp()
            ):
                continue
            if (
                not name
                or not path.startswith("/")
                or subs not in {"TRUE", "FALSE"}
            ):
                raise ValueError
            entries.append(
                CookieEntry(
                    domain,
                    subs == "TRUE",
                    path,
                    secure == "TRUE",
                    expiry,
                    name,
                    value,
                    http_only,
                )
            )
            lines.append(("#HttpOnly_" if http_only else "") + line)
        names = {entry.name for entry in entries}
        auth = {"SAPISID", "__Secure-1PAPISID", "__Secure-3PAPISID"}
        if "LOGIN_INFO" not in names or not (auth & names):
            raise SessionFailure("source_login_required")
        relevant = [
            e.expires
            for e in entries
            if e.expires and (e.name == "LOGIN_INFO" or e.name in auth)
        ]
        expiration = (
            datetime.fromtimestamp(min(relevant), timezone.utc).replace(
                tzinfo=None
            )
            if relevant
            else None
        )
        return CookieExport(
            ("\n".join(lines) + "\n").encode(), tuple(entries), expiration
        )
    except (UnicodeError, ValueError) as error:
        if isinstance(error, SessionFailure):
            raise
        raise SessionFailure("invalid_cookie_export") from None
