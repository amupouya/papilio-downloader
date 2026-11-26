import sys
from json import dumps
from logging import WARNING

from aiohttp import ClientTimeout
from anyio import run, to_thread
from gallery_dl import config, exception, extractor, output
from gallery_dl.extractor.message import Message
from pydantic import ValidationError
from requests import RequestException, Session

from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.gallerydl.transport import (
    GalleryTransportError,
    GuardedGalleryHTTP,
)
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.sessions import (
    public_http_session,
    worker_proxy_port,
)
from src.shared.infra.media.metadata import ProviderFacts


def extract(
    http: PublicHTTPClient, request: GalleryRequest
) -> dict[str, object]:
    config.set(("extractor",), "retries", 0)
    config.set(("cache",), "file", ":memory:")
    with Session() as session:
        session.trust_env = False
        session.mount("https://", GuardedGalleryHTTP(http, request.hosts))
        session.adapters.pop("http://").close()
        items: list[dict[str, object]] = []
        _read(session, request, request.url, items, depth=0)
    if not items:
        raise ExtractionError("no_selected_media")
    return {"items": items}


def _read(
    session: Session,
    request: GalleryRequest,
    url: str,
    items: list[dict[str, object]],
    *,
    depth: int,
) -> None:
    native = extractor.find(url)
    if (
        native is None
        or native.category != request.category
        or native.subcategory not in request.subcategories
        or depth > 2
    ):
        raise ExtractionError("unsupported_gallery_source")
    native.session = session
    pending: int | None = None
    try:
        for message, target, metadata in native:
            if message in {Message.Queue, Message.Directory} and pending:
                raise ExtractionError("incomplete_gallery")
            if message == Message.Queue:
                _read(session, request, target, items, depth=depth + 1)
            elif message == Message.Directory:
                count = metadata.get("count")
                pending = count if type(count) is int and count >= 0 else None
            elif message == Message.Url:
                if len(items) >= request.max_items:
                    raise ExtractionError("media_collection_too_large")
                if pending is not None:
                    if pending == 0:
                        raise ExtractionError("incomplete_gallery")
                    pending -= 1
                item: dict[str, object] = {"url": target}
                item.update(
                    {
                        key: metadata[key]
                        for key in (
                            "extension",
                            "title",
                            "description",
                            "duration",
                            "filesize",
                            "height",
                            "width",
                        )
                        if isinstance(metadata.get(key), (str, int, float))
                    }
                )
                if metadata.get("_ytdl_manifest") == "hls":
                    item.update(
                        url=target.removeprefix("ytdl:"), protocol="m3u8"
                    )
                item.update(ProviderFacts.select(metadata))
                headers = metadata.get("_http_headers")
                if isinstance(headers, dict):
                    agent = headers.get("User-Agent")
                    if isinstance(agent, str):
                        item["http_headers"] = {"User-Agent": agent}
                items.append(item)
    except GalleryTransportError as error:
        raise ExtractionError(str(error)) from None
    except (exception.AuthenticationError, exception.AuthorizationError):
        raise ExtractionError("source_authentication_required") from None
    except exception.NotFoundError:
        raise ExtractionError("media_unavailable") from None
    except (
        exception.GalleryDLException,
        RequestException,
        KeyError,
        TypeError,
    ):
        raise ExtractionError("gallery_unavailable") from None
    if native.status or pending:
        raise ExtractionError("incomplete_gallery")


async def _run(request: GalleryRequest) -> dict[str, object]:
    async with public_http_session(
        timeout=ClientTimeout(total=10, connect=6, sock_read=6),
        connections=2,
        proxy_port=worker_proxy_port(),
    ) as http:
        result = await to_thread.run_sync(extract, http, request)
        return result


def main() -> None:
    output.initialize_logging(WARNING)
    try:
        request = GalleryRequest.model_validate_json(
            sys.stdin.buffer.read(16 * 1024)
        )
        sys.stdout.write(dumps(run(_run, request)))
    except ValidationError:
        sys.stdout.write("invalid_extraction_request")
        raise SystemExit(1) from None
    except ExtractionError as error:
        sys.stdout.write(str(error))
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
