"""Bounded metadata child; search never occupies the transfer semaphore."""

import asyncio
import os
import signal
import sys

from downloader_contracts.search import SourceSearchPage, SourceSearchRequest
from src.config.settings import Runtime


class SearchProcess:
    def __init__(self, config: Runtime):
        self.seconds = config.search_seconds
        self.cache_root = config.search_cache_root
        self.capacity = asyncio.Lock()

    async def page(self, request: SourceSearchRequest) -> SourceSearchPage:
        if self.capacity.locked():
            raise ValueError("search_busy")
        async with self.capacity:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "src.modules.sources.infra.search_child",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True,
                limit=1_000_001,
                env={
                    "PD_SEARCH_CACHE_ROOT": str(self.cache_root),
                    **{
                        key: os.environ[key]
                        for key in (
                            "PATH",
                            "PYTHONPATH",
                            "SSL_CERT_FILE",
                            "PYTHONDONTWRITEBYTECODE",
                        )
                        if key in os.environ
                    },
                },
            )
            try:
                async with asyncio.timeout(self.seconds):
                    output, _ = await process.communicate(
                        request.model_dump_json().encode()
                    )
                if process.returncode or len(output) > 1_000_000:
                    raise ValueError("search_unavailable")
                page = SourceSearchPage.model_validate_json(output)
                return page
            except (OSError, TimeoutError, ValueError):
                raise ValueError("search_unavailable") from None
            finally:
                if process.returncode is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    await process.wait()
