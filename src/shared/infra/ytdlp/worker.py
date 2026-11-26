import sys
from json import dumps

from aiohttp import ClientTimeout
from anyio import run, to_thread
from pydantic import ValidationError

from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.http.sessions import (
    public_http_session,
    worker_proxy_port,
)
from src.shared.infra.ytdlp.engine import extract
from src.shared.infra.ytdlp.schemas import ExtractionRequest


async def _run(request: ExtractionRequest) -> dict[str, object]:
    timeout = ClientTimeout(total=10, connect=6, sock_read=6)
    async with public_http_session(
        timeout=timeout, connections=2, proxy_port=worker_proxy_port()
    ) as http:
        result = await to_thread.run_sync(extract, http, request)
        return result


def main() -> None:
    try:
        limit = 64 * 1024
        payload = sys.stdin.buffer.read(limit + 1)
        if len(payload) > limit:
            raise ExtractionError("invalid_extraction_request")
        request = ExtractionRequest.model_validate_json(payload)
        sys.stdout.write(dumps(run(_run, request)))
    except ValidationError:
        sys.stdout.write("invalid_extraction_request")
        raise SystemExit(1) from None
    except ExtractionError as error:
        sys.stdout.write(str(error))
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
