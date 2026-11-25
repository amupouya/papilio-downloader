from email.message import Message
from io import BytesIO

from aiohttp import ClientError
from anyio import from_thread
from gallery_dl.exception import ControlException
from requests import PreparedRequest, Response
from requests.adapters import HTTPAdapter
from urllib3 import HTTPResponse

from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError


class GalleryTransportError(ControlException):
    """Abort native extraction with a sanitized transport failure."""


class GalleryResponseBody(BytesIO):
    def __init__(self, body: bytearray, headers: Message) -> None:
        super().__init__(body)
        self.msg = headers

    def isclosed(self) -> bool:
        return self.closed


class GuardedGalleryHTTP(HTTPAdapter):
    def __init__(self, http: PublicHTTPClient, hosts: tuple[str, ...]) -> None:
        super().__init__()
        self.http = http
        self.hosts = hosts
        self.remaining = 32 * 1024 * 1024
        self.requests = 0

    def send(
        self, request: PreparedRequest, *args: object, **kwargs: object
    ) -> Response:
        """Use the guarded HTTP pool for one native Requests hop."""
        try:
            return from_thread.run(self._send, request)
        except PublicHTTPError as error:
            raise GalleryTransportError(error.code.value) from None
        except (ClientError, TimeoutError):
            raise GalleryTransportError("transfer_failed") from None

    async def _send(self, request: PreparedRequest) -> Response:
        method, url, data = request.method, request.url, request.body
        if url is None or method not in {"GET", "HEAD", "POST"}:
            raise GalleryTransportError("invalid_extraction_request")
        target = self.http.urls.parse(url)
        host = target.raw_host or ""
        if target.scheme != "https" or not any(
            host == item or host.endswith("." + item) for item in self.hosts
        ):
            raise GalleryTransportError("unsafe_destination")
        if isinstance(data, str):
            data = data.encode()
        if data is not None and (
            not isinstance(data, bytes) or len(data) > 1024 * 1024
        ):
            raise GalleryTransportError("invalid_extraction_request")
        self.requests += 1
        if self.requests > 50:
            raise GalleryTransportError("extraction_request_limit")
        headers = {
            key: value
            for key, value in (request.headers or {}).items()
            if isinstance(value, str)
            and key.lower()
            not in {
                "host",
                "proxy-authorization",
                "accept-encoding",
                "content-length",
            }
        }
        headers["Accept-Encoding"] = "identity"
        async with self.http.request(
            method, url, headers=headers, data=data
        ) as response:
            if response.status == 401:
                raise GalleryTransportError("source_authentication_required")
            if (
                response.headers.get("Content-Encoding", "identity").lower()
                != "identity"
            ):
                raise GalleryTransportError("unsupported_encoding")
            limit = min(self.remaining, 8 * 1024 * 1024)
            body = bytearray()
            async for chunk in response.content.iter_chunked(64 * 1024):
                if len(body) + len(chunk) > limit:
                    raise GalleryTransportError("file_too_large")
                body.extend(chunk)
            self.remaining -= len(body)
            message = Message()
            for key, value in response.headers.items():
                message[key] = value
            stream = GalleryResponseBody(body, message)
            raw = HTTPResponse(
                body=stream,
                headers=response.headers,
                status=response.status,
                reason=response.reason,
                preload_content=False,
                # Requests only needs the body and cookie-header interfaces.
                original_response=stream,  # pyright: ignore[reportArgumentType]
            )
            result = self.build_response(request, raw)
        return result
