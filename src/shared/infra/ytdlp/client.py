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

from src.shared.infra.ytdlp.errors import ExtractionError
from src.shared.infra.ytdlp.schemas import ExtractionRequest

_WORKER = "src.shared.infra.ytdlp.worker"


class YTDLP:
    def __init__(self) -> None:
        self.capacity = Semaphore(1)

    async def extract(self, request: ExtractionRequest) -> dict[str, object]:
        """Return selected media metadata from one isolated extraction.

        Args:
            request: Provider-owned extractor, URL, format and allowed hosts.
        Returns:
            Metadata for the selected media.
        Raises:
            ExtractionError: The worker failed or exceeded a limit.
        """
        try:
            with fail_after(45):
                async with self.capacity:
                    data = await self._run(request.model_dump_json())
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

    @staticmethod
    async def _run(request: str) -> bytearray:
        environment = {
            "PATH": os.environ.get("PATH", os.defpath),
            "PYTHONNOUSERSITE": "1",
            "YTDLP_NO_PLUGINS": "1",
        }
        async with await open_process(
            (sys.executable, "-m", _WORKER),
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
                    if len(reply) + len(chunk) > 128 * 1024:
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
