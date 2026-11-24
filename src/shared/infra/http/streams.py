from collections.abc import AsyncGenerator

from aiohttp import ClientError, ClientResponse

from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError


def check_body(response: ClientResponse, max_bytes: int) -> None:
    """Reject encoded, empty, or oversized bodies from response headers."""
    encoding = response.headers.get("Content-Encoding", "identity").lower()
    if encoding != "identity":
        raise PublicHTTPError(HTTPFailure.UNSUPPORTED_ENCODING)
    size = response.content_length
    if size == 0:
        raise PublicHTTPError(HTTPFailure.EMPTY_FILE)
    if size is not None and size > max_bytes:
        raise PublicHTTPError(HTTPFailure.FILE_TOO_LARGE)


def body_chunks(
    response: ClientResponse, *, max_bytes: int
) -> AsyncGenerator[bytes]:
    """Check headers, then return a bounded native response iterator."""
    check_body(response, max_bytes)
    return _read_chunks(response, max_bytes)


async def _read_chunks(
    response: ClientResponse, max_bytes: int
) -> AsyncGenerator[bytes]:
    received = 0
    try:
        async for chunk in response.content.iter_chunked(64 * 1024):
            received += len(chunk)
            if received > max_bytes:
                raise PublicHTTPError(HTTPFailure.FILE_TOO_LARGE)
            yield chunk
    except (ClientError, TimeoutError):
        raise PublicHTTPError(HTTPFailure.TRANSFER_FAILED) from None
    if not received:
        raise PublicHTTPError(HTTPFailure.EMPTY_FILE)
