from collections.abc import Mapping
from io import BytesIO

from aiohttp import ClientError, ClientResponse
from anyio import from_thread
from yt_dlp.cookies import YoutubeDLCookieJar
from yt_dlp.networking import Request, Response
from yt_dlp.networking.exceptions import HTTPError, TransportError

from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.ytdlp.schemas import ExtractionRequest

_HEADERS = {
    "accept",
    "accept-language",
    "content-type",
    "origin",
    "referer",
    "user-agent",
}
_YOUTUBE_AUTH_HEADERS = frozenset(
    {"authorization", "x-goog-authuser", "x-goog-pageid", "x-origin"}
)
_YOUTUBE_AUTH_HOSTS = frozenset({"www.youtube.com", "youtubei.googleapis.com"})
_X_GUEST_HEADERS = frozenset({"authorization", "x-guest-token"})


class ExtractionTransport:
    def __init__(
        self,
        http: PublicHTTPClient,
        request: ExtractionRequest,
        *,
        cookies: YoutubeDLCookieJar | None = None,
    ) -> None:
        self.http = http
        self.hosts = request.hosts
        self.cookies = cookies
        self.x_space = request.extractor == "TwitterSpaces"
        self.headers = _HEADERS | {
            key for key in request.provider_headers if key.startswith("x-")
        }
        if cookies is not None:
            self.headers = self.headers | _YOUTUBE_AUTH_HEADERS
        if self.x_space:
            self.headers = self.headers | _X_GUEST_HEADERS
        self.failure: str | None = None
        self.requests = 0
        self.remaining = 32 * 1024 * 1024

    def open(self, req: object, defaults: Mapping[str, str]) -> Response:
        """Send extractor requests through the guarded HTTP client."""
        request = Request(req) if isinstance(req, str) else req
        if not isinstance(request, Request):
            raise TransportError("unsupported_request")
        try:
            response = from_thread.run(self._fetch, request, defaults)
        except PublicHTTPError as error:
            self.failure = error.code.value
            raise TransportError(self.failure) from None
        except (ClientError, TimeoutError):
            self.failure = "transfer_failed"
            raise TransportError(self.failure) from None
        if not 200 <= response.status < 300:
            self.failure = f"http_{response.status}"
            raise HTTPError(response)
        return response

    async def _fetch(
        self, request: Request, defaults: Mapping[str, str]
    ) -> Response:
        url = request.url
        method = request.method
        data = request.data
        if method not in {"GET", "HEAD", "POST"} or (
            data is not None
            and (not isinstance(data, bytes) or len(data) > 1024 * 1024)
        ):
            raise PublicHTTPError(HTTPFailure.INVALID_URL)
        headers = {
            key.lower(): value
            for key, value in (dict(defaults) | dict(request.headers)).items()
            if key.lower() in self.headers
        }
        for _ in range(6):
            self._check_host(url)
            hop_headers = self._authenticated_headers(url, headers)
            self.requests += 1
            if self.requests > 32:
                raise PublicHTTPError(HTTPFailure.TRANSFER_FAILED)
            async with self.http.request(
                method, url, headers=hop_headers, data=data
            ) as response:
                if response.status not in REDIRECT_STATUSES:
                    result = await self._response(response)
                    return result
                target = self.http.redirect(response)
                if response.status == 303 or (
                    method == "POST" and response.status in {301, 302}
                ):
                    method, data = "GET", None
                if target.origin() != response.url.origin():
                    if data is not None:
                        raise PublicHTTPError(HTTPFailure.INVALID_REDIRECT)
                    headers = {
                        key: value
                        for key, value in headers.items()
                        if key.lower()
                        in {"accept", "user-agent", "accept-language"}
                    }
                url = str(target)
        raise PublicHTTPError(HTTPFailure.INVALID_REDIRECT)

    def _authenticated_headers(
        self, url: str, headers: dict[str, str]
    ) -> dict[str, str]:
        if self.x_space:
            target = self.http.urls.parse(url)
            path = target.path
            api = target.raw_host == "api.x.com" and (
                path == "/1.1/guest/activate.json"
                or path.startswith("/1.1/live_video_stream/status/")
            )
            graphql = (
                target.raw_host == "x.com"
                and path.startswith("/i/api/graphql/")
                and path.endswith("/AudioSpaceById")
            )
            if target.port == 443 and (api or graphql):
                result = headers
            else:
                result = {
                    key: value
                    for key, value in headers.items()
                    if key not in _X_GUEST_HEADERS
                }
        elif self.cookies is None:
            result = headers
        else:
            host = self.http.urls.parse(url).raw_host
            outbound = headers.copy()
            if host not in _YOUTUBE_AUTH_HOSTS:
                for key in _YOUTUBE_AUTH_HEADERS:
                    outbound.pop(key, None)
            if host == "youtube.com" or (
                host and host.endswith(".youtube.com")
            ):
                if cookie := self.cookies.get_cookie_header(url):
                    outbound["cookie"] = cookie
            result = outbound
        return result

    def _check_host(self, url: str) -> None:
        target = self.http.urls.parse(url)
        host = target.raw_host or ""
        if target.scheme != "https" or not any(
            host == domain or host.endswith("." + domain)
            for domain in self.hosts
        ):
            raise PublicHTTPError(HTTPFailure.UNSAFE_DESTINATION)

    async def _response(self, response: ClientResponse) -> Response:
        if (
            response.headers.get("Content-Encoding", "identity").lower()
            != "identity"
        ):
            raise PublicHTTPError(HTTPFailure.UNSUPPORTED_ENCODING)
        limit = min(self.remaining, 8 * 1024 * 1024)
        body = bytearray()
        async for chunk in response.content.iter_chunked(64 * 1024):
            if len(body) + len(chunk) > limit:
                raise PublicHTTPError(HTTPFailure.FILE_TOO_LARGE)
            body.extend(chunk)
        self.remaining -= len(body)
        return Response(
            BytesIO(body),
            str(response.url),
            dict(response.headers),
            status=response.status,
        )
