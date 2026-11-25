import re
from time import monotonic
from urllib.parse import urlsplit

from anyio import Lock

from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError

_SCRIPTS = re.compile(
    rb'<script\b[^>]*\bsrc=["\'](https://[^"\']+)["\']', re.I
)
_CLIENT_ID = re.compile(rb'\bclient_id\s*:\s*["\']([A-Za-z0-9]{32})["\']')


class SoundCloudIdentity:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http
        self.lock = Lock()
        self.client_id: str | None = None
        self.expires = 0.0

    async def public_id(self) -> str:
        """Cache the anonymous browser client identifier."""
        async with self.lock:
            if self.client_id is not None and monotonic() < self.expires:
                return self.client_id
            page = await self.http.read("https://soundcloud.com/")
            scripts = _SCRIPTS.findall(page)
            for source in reversed(scripts[-12:]):
                url = source.decode("ascii", errors="ignore")
                parsed = urlsplit(url)
                if (
                    parsed.hostname != "a-v2.sndcdn.com"
                    or parsed.username is not None
                ):
                    continue
                try:
                    body = await self.http.read(url, max_bytes=8 * 1024 * 1024)
                except MediaSourceError:
                    continue
                if match := _CLIENT_ID.search(body):
                    client_id = match[1].decode("ascii")
                    self.client_id = client_id
                    self.expires = monotonic() + 600
                    return client_id
            raise MediaSourceError("soundcloud_client_unavailable")
