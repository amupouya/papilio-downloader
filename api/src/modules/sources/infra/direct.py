import asyncio
import hashlib
import shutil
import socket
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urljoin

import aiohttp
from aiohttp.abc import AbstractResolver, ResolveResult
from papilio.infra.files.reader import FileReader
from papilio.infra.files.writer import FileWriter

from downloader_contracts.api import TransferProgress
from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile
from src.modules.sources.domain.errors import (
    ExtractionRequired,
    TransferFailed,
)
from src.modules.sources.domain.media import requires_extraction
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import (
    public_address,
    safe_filename,
    validate_url,
)
from src.modules.sources.infra.failures import log_source_diagnostic


class PublicResolver(AbstractResolver):
    """Resolve once at socket creation and refuse every non-public result."""

    async def resolve(
        self,
        host: str,
        port: int = 0,
        family: int = socket.AF_INET,
    ) -> list[ResolveResult]:
        addresses = await asyncio.get_running_loop().getaddrinfo(
            host,
            port,
            family=family,
            type=socket.SOCK_STREAM,
        )
        if not addresses or any(
            not public_address(str(entry[4][0])) for entry in addresses
        ):
            raise TransferFailed("unsafe_url")
        return [
            ResolveResult(
                hostname=host,
                host=str(entry[4][0]),
                port=port,
                family=entry[0],
                proto=entry[2],
                flags=socket.AI_NUMERICHOST,
            )
            for entry in addresses
        ]

    async def close(self) -> None:
        return None


class DirectTransfer:
    def __init__(self, config: Runtime):
        self.config = config

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
    ) -> SourceFile:
        try:
            validate_url(url)
        except ValueError:
            raise TransferFailed("unsafe_url") from None
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                result = await self._download(id, token, url, progress)
                return result
        except aiohttp.TooManyRedirects:
            raise TransferFailed("too_many_redirects") from None
        except TransferFailed:
            raise
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError):
            raise TransferFailed("transfer_failed") from None

    async def _download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
    ) -> SourceFile:
        root = self.config.artifact_root
        await asyncio.to_thread(root.mkdir, parents=True, exist_ok=True)
        disk = await asyncio.to_thread(shutil.disk_usage, root)
        if disk.free < self.config.max_bytes + 100_000_000:
            raise TransferFailed("storage_full")
        path = root / f"{id}-{token}.part"
        connector = aiohttp.TCPConnector(
            resolver=PublicResolver(),
            use_dns_cache=False,
            limit=1,
        )
        timeout = aiohttp.ClientTimeout(
            total=None, sock_connect=10, sock_read=20
        )
        trace = aiohttp.TraceConfig()
        trace.on_request_redirect.append(validate_redirect)
        async with aiohttp.ClientSession(
            connector=connector,
            trace_configs=[trace],
            timeout=timeout,
            trust_env=False,
            auto_decompress=False,
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={
                "Accept-Encoding": "identity",
                "User-Agent": "PapilioDownloader/0.2",
            },
        ) as client:
            validate_url(url)
            async with client.get(
                url, allow_redirects=True, max_redirects=6
            ) as response:
                if response.status == 403 and response.content_type in {
                    "text/html",
                    "application/xhtml+xml",
                }:
                    # A page can refuse the plain file client while its
                    # public extractor works. Hand off before reading bytes;
                    # no credentials or network checks are bypassed.
                    log_source_diagnostic(
                        id,
                        "direct_handoff",
                        {"reason": "http_error", "http_status": 403},
                    )
                    raise ExtractionRequired(str(response.url))
                if response.status != 200:
                    log_source_diagnostic(
                        id,
                        "direct_response",
                        {
                            "reason": "http_error",
                            "http_status": response.status,
                        },
                    )
                    raise TransferFailed("source_unavailable")
                if requires_extraction(
                    str(response.url),
                    response.content_type,
                    response.headers.get("Content-Encoding", "identity"),
                ):
                    raise ExtractionRequired(str(response.url))
                expected = response.content_length
                if expected is not None and expected > self.config.max_bytes:
                    raise TransferFailed("too_large")
                source = BoundedMediaReader(
                    response.content,
                    self.config,
                    progress,
                    expected,
                    safe_filename(str(response.url)),
                )
                size = await FileWriter().write_stream(
                    path, FileReader().chunks(source), mode="xb"
                )
                if not size or (expected is not None and size != expected):
                    raise TransferFailed("incomplete_file")
                checksum = await asyncio.to_thread(fingerprint, path)
                await asyncio.to_thread(
                    path.rename, root / f"{id}-{token}.dat"
                )
                await FileWriter().write_text(
                    root / f"{id}-{token}.sha256", checksum
                )
                continuing = await progress(
                    TransferProgress(
                        bytes=size,
                        percent=100,
                        basis="bytes",
                        completed_items=1,
                        total_items=1,
                    )
                )
                if not continuing:
                    raise TransferFailed("cancelled")
                return SourceFile(size, safe_filename(str(response.url)))


class BoundedMediaReader:
    def __init__(
        self,
        content: aiohttp.StreamReader,
        config: Runtime,
        progress: Callable[[TransferProgress], Awaitable[bool]],
        total: int | None,
        title: str,
    ):
        self.content, self.config, self.progress = content, config, progress
        self.size = 0
        self.checkpoint = 0.0
        self.total = total
        self.title = title

    async def read(self, size: int = -1) -> bytes:
        chunk = await self.content.read(size)
        self.size += len(chunk)
        if self.size > self.config.max_bytes:
            raise TransferFailed("too_large")
        if chunk and time.monotonic() - self.checkpoint >= 1:
            disk = await asyncio.to_thread(
                shutil.disk_usage, self.config.artifact_root
            )
            if disk.free < 100_000_000:
                raise TransferFailed("storage_full")
            continuing = await self.progress(
                TransferProgress(
                    bytes=self.size,
                    percent=min(99, int(100 * self.size / self.total))
                    if self.total
                    else None,
                    basis="bytes" if self.total else None,
                    total_items=1,
                    title=self.title,
                )
            )
            if not continuing:
                raise TransferFailed("cancelled")
            self.checkpoint = time.monotonic()
        return chunk


async def validate_redirect(
    client, context, params: aiohttp.TraceRequestRedirectParams
):
    location = params.response.headers.get("Location")
    if not location:
        raise TransferFailed("transfer_failed")
    try:
        target = validate_url(urljoin(str(params.url), location))
    except ValueError:
        raise TransferFailed("unsafe_url") from None
    if source_platform(target) is not None:
        # The selected extractor will validate DNS/connection again. Do not
        # fetch a provider landing page through the unauthenticated file path.
        raise ExtractionRequired(target)


def fingerprint(path) -> str:
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return digest
