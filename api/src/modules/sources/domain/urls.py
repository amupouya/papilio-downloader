import ipaddress
import re
from urllib.parse import unquote, urlsplit


def public_address(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
        return address.is_global and not address.is_multicast
    except ValueError:
        return False


def validate_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.fragment
            or len(value) > 2048
            or any(ord(char) < 33 for char in value)
        ):
            raise ValueError
        if parts.port not in (None, 80 if parts.scheme == "http" else 443):
            raise ValueError
        try:
            ipaddress.ip_address(parts.hostname)
        except ValueError:
            if parts.hostname.lower().rstrip(".") == "localhost":
                raise ValueError
        else:
            if not public_address(parts.hostname):
                raise ValueError
        return value
    except ValueError:
        raise ValueError("unsafe_url") from None


def safe_filename(url: str) -> str:
    name = unquote(urlsplit(url).path).rsplit("/", 1)[-1]
    return safe_title(name) or "download.dat"


def safe_title(value: str) -> str:
    """Sanitize metadata text without interpreting it as a URL."""
    name = re.sub(r"[^\w.() -]", "_", value, flags=re.UNICODE)
    return name.strip(" .")[:120]


def safe_media_filename(title: str, suffix: str) -> str:
    """Preserve the verified container extension within the filename budget."""
    if not re.fullmatch(r"\.[A-Za-z0-9]{1,10}", suffix):
        raise ValueError("incomplete_file")
    name = safe_title(title)[: 120 - len(suffix)].rstrip(" .") or "download"
    return name + suffix.lower()
