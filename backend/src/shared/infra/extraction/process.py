import os
import re
import signal
import sys
from contextlib import suppress
from json import loads
from subprocess import DEVNULL, PIPE

from anyio import (
    BrokenResourceError,
    ClosedResourceError,
    Semaphore,
    fail_after,
    open_process,
)

from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.http.proxy import PROXY_PORT_ENV


class ExtractorProcess:
    def __init__(self, proxy_port: int | None = None) -> None:
        self.capacity = Semaphore(3)
        self.proxy_port = proxy_port

    async def exchange(self, worker: str, request: str) -> dict[str, object]:
        """Return selected media metadata from one isolated extraction.

        Args:
            worker: The internal extraction entrypoint.
            request: The encoded provider request.
        Returns:
            Metadata for the selected media.
        Raises:
            ExtractionError: The worker failed or exceeded a limit.
        """
        try:
            with fail_after(45):
                async with self.capacity:
                    data = await self._run(worker, request)
        except TimeoutError:
            raise ExtractionError("extraction_timeout") from None
        except (OSError, BrokenResourceError, ClosedResourceError):
            raise ExtractionError("extractor_unavailable") from None
        try:
            result = loads(data)
        except ValueError:
            raise ExtractionError("invalid_extraction_reply") from None
        if not isinstance(result, dict):
            raise ExtractionError("invalid_extraction_reply")
        return result

    async def _run(self, worker: str, request: str) -> bytearray:
        environment = {
            "PATH": os.environ.get("PATH", os.defpath),
            "PYTHONNOUSERSITE": "1",
            "YTDLP_NO_PLUGINS": "1",
        }
        if self.proxy_port is not None:
            environment[PROXY_PORT_ENV] = str(self.proxy_port)
        async with await open_process(
            (sys.executable, "-m", worker),
            env=environment,
            stdin=PIPE,
            stdout=PIPE,
            stderr=DEVNULL,
            start_new_session=True,
        ) as process:
            try:
                assert process.stdin is not None and process.stdout is not None
                async with process.stdin:
                    await process.stdin.send(request.encode())
                reply = bytearray()
                async for chunk in process.stdout:
                    if len(reply) + len(chunk) > 3 * 1024 * 1024:
                        raise ExtractionError("extraction_reply_too_large")
                    reply.extend(chunk)
                status = await process.wait()
            finally:
                if process.returncode is None:
                    with suppress(ProcessLookupError):
                        os.killpg(process.pid, signal.SIGKILL)
        if status != 0:
            reason = reply.decode("ascii", errors="replace")
            if not re.fullmatch(r"[a-z0-9_]{1,64}", reason):
                reason = "extraction_failed"
            raise ExtractionError(reason)
        return reply
