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
    name = re.sub(r"[^\w.() -]", "_", name, flags=re.UNICODE)
    return name.strip(" .")[:120] or "download.dat"
