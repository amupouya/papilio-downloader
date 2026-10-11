import asyncio
import hashlib
import shutil
import socket
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urljoin

import aiohttp
from aiohttp.abc import AbstractResolver, ResolveResult

from src.config.settings import Runtime
from src.modules.sources.domain.urls import (
    public_address,
    safe_filename,
    validate_url,
)


class TransferFailed(ValueError):
    pass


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
        progress: Callable[[int], Awaitable[bool]],
    ) -> tuple[int, str]:
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                return await self._download(id, token, url, progress)
        except TransferFailed:
            raise
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError):
            raise TransferFailed("transfer_failed") from None

    async def _download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[int], Awaitable[bool]],
    ) -> tuple[int, str]:
        root = self.config.artifact_root
        root.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(root).free < self.config.max_bytes + 100_000_000:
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
        async with aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            trust_env=False,
            auto_decompress=False,
            cookie_jar=aiohttp.DummyCookieJar(),
            headers={
                "Accept-Encoding": "identity",
                "User-Agent": "PapilioDownloader/0.2",
            },
        ) as client:
            for _ in range(6):
                validate_url(url)
                async with client.get(url, allow_redirects=False) as response:
                    if response.status in {301, 302, 303, 307, 308}:
                        if not response.headers.get("Location"):
                            raise TransferFailed("transfer_failed")
                        url = urljoin(url, response.headers["Location"])
                        continue
                    if response.status != 200:
                        raise TransferFailed("source_unavailable")
                    if (
                        response.content_type
                        in {
                            "text/html",
                            "application/xhtml+xml",
                            "application/json",
                        }
                        or response.headers.get("Content-Encoding", "identity")
                        != "identity"
                    ):
                        raise TransferFailed("direct_link_required")
                    expected = response.content_length
                    if (
                        expected is not None
                        and expected > self.config.max_bytes
                    ):
                        raise TransferFailed("too_large")
                    size, checkpoint = 0, 0.0
                    digest = hashlib.sha256()
                    with path.open("xb") as output:
                        async for chunk in response.content.iter_chunked(
                            65536
                        ):
                            size += len(chunk)
                            if size > self.config.max_bytes:
                                raise TransferFailed("too_large")
                            if time.monotonic() - checkpoint >= 1:
                                if shutil.disk_usage(root).free < 100_000_000:
                                    raise TransferFailed("storage_full")
                                if not await progress(size):
                                    raise TransferFailed("cancelled")
                                checkpoint = time.monotonic()
                            output.write(chunk)
                            digest.update(chunk)
                    if not size or (expected is not None and size != expected):
                        raise TransferFailed("incomplete_file")
                    path.rename(root / f"{id}-{token}.dat")
                    # Keep the integrity fingerprint beside the artifact.
                    (root / f"{id}-{token}.sha256").write_text(
                        digest.hexdigest()
                    )
                    return size, safe_filename(url)
            raise TransferFailed("too_many_redirects")
