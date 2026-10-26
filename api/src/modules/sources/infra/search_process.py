"""Single warm, bounded metadata child; separate from transfer capacity."""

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
        self.process: asyncio.subprocess.Process | None = None
        self.used = 0

    async def warm(self):
        if self.process is not None and self.process.returncode is None:
            return
        self.used = 0
        self.process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "src.modules.sources.infra.search_child",
            "--serve",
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
            assert self.process.stdout is not None
            async with asyncio.timeout(self.seconds):
                ready = await self.process.stdout.readline()
            if ready != b'{"ready":true}\n':
                raise ValueError("search_unavailable")
        except BaseException:
            await self.close()
            raise

    async def page(self, request: SourceSearchRequest) -> SourceSearchPage:
        if self.capacity.locked():
            raise ValueError("search_busy")
        async with self.capacity:
            try:
                async with asyncio.timeout(self.seconds):
                    await self.warm()
                    process = self.process
                    assert process and process.stdin and process.stdout
                    process.stdin.write(
                        request.model_dump_json().encode() + b"\n"
                    )
                    await process.stdin.drain()
                    output = await process.stdout.readline()
                if len(output) > 1_000_000:
                    raise ValueError("search_unavailable")
                page = SourceSearchPage.model_validate_json(output)
                self.used += 1
                if self.used >= 128:
                    await self.close()
                return page
            except asyncio.CancelledError:
                await self.close()
                raise
            except (OSError, TimeoutError, ValueError):
                await self.close()
                raise ValueError("search_unavailable") from None

    async def close(self):
        process, self.process = self.process, None
        if process is not None:
            if process.returncode is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            await process.wait()
