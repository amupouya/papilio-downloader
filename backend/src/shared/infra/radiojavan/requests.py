from urllib.parse import urlencode

from pydantic import SecretStr

from src.shared.media.errors import MediaSourceError


def public_catalogue_url(endpoint: str, identity: str) -> str:
    return f"https://www.radiojavan.com/api2/{endpoint}?" + urlencode(
        {"id": identity}
    )


def catalogue_request(
    endpoint: str, identity: str, api_key: SecretStr
) -> tuple[str, dict[str, str]]:
    key = api_key.get_secret_value()
    if not key or not key.isascii() or not key.isalnum():
        raise MediaSourceError("radiojavan_api_key_required")
    params = urlencode({"id": identity})
    return (
        f"https://play.radiojavan.com/api/p/{endpoint}?{params}",
        {
            "Accept": "application/json",
            "x-api-key": key,
            "x-rj-user-agent": "Radio Javan/5.1.0 (Web) com.radioJavan.rj.web",
            "x-rj-proxy-client": "client",
        },
    )
