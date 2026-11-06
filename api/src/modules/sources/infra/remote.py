"""Authenticated extraction through a private SSH-forwarded Unix socket."""

import asyncio
import base64
import hashlib
import shutil
from uuid import UUID

import aiohttp
from pydantic import SecretBytes

from downloader_contracts.engine import ExtractionEvent, ExtractionRequest
from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile, SourceMember
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.interfaces import Progress


async def disk_call(fn, *args):
    pending = asyncio.create_task(asyncio.to_thread(fn, *args))
    try:
        return await asyncio.shield(pending)
    except asyncio.CancelledError:
        await pending
        raise


class RemoteExtractor:
    def __init__(self, config: Runtime):
        self.config = config

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Progress,
        cookies: SecretBytes | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        validate_url(url)
        if (
            self.config.source_engine_socket is None
            or self.config.source_engine_key is None
        ):
            raise TransferFailed("source_engine_unavailable")
        request = ExtractionRequest(
            id=UUID(id),
            token=UUID(token),
            url=url,
            profile=profile,
            max_bytes=self.config.max_bytes,
            fragment_concurrency=self.config.source_fragment_concurrency,
            cookies=base64.b64encode(cookies.get_secret_value()).decode()
            if cookies is not None
            else None,
        )
        connector = aiohttp.UnixConnector(
            path=str(self.config.source_engine_socket)
        )
        try:
            async with aiohttp.ClientSession(
                connector=connector,
                trust_env=False,
                timeout=aiohttp.ClientTimeout(
                    total=self.config.transfer_seconds, sock_connect=5
                ),
                read_bufsize=1_000_000,
                headers={
                    "X-Engine-Key": (
                        self.config.source_engine_key.get_secret_value()
                    )
                },
            ) as client:
                async with client.post(
                    "http://source-engine/extract",
                    json=request.model_dump(mode="json"),
                ) as response:
                    response.raise_for_status()
                    result = await self.receive(
                        response.content, request, progress
                    )
                    return result
        except (aiohttp.ClientError, TimeoutError, OSError):
            raise TransferFailed("source_engine_unavailable") from None

    async def receive(self, stream, request, progress: Progress) -> SourceFile:
        artifact = None
        for _ in range(1000):
            line = await stream.readline()
            if not line or len(line) > 2_000_000:
                raise TransferFailed("incomplete_file")
            try:
                event = ExtractionEvent.model_validate_json(line)
            except ValueError:
                raise TransferFailed("incomplete_file") from None
            if event.kind == "error":
                allowed = {
                    "too_large",
                    "login_required",
                    "source_unavailable",
                    "matching_track_unavailable",
                    "incomplete_catalogue",
                    "spotify_unavailable",
                    "unsupported_source",
                    "collection_unsupported",
                    "unsafe_url",
                    "incomplete_file",
                    "storage_full",
                }
                raise TransferFailed(
                    event.error
                    if event.error in allowed
                    else "transfer_failed"
                )
            if event.kind == "artifact":
                artifact = event.artifact
                break
            if event.progress is None:
                raise TransferFailed("incomplete_file")
            if not await progress(event.progress):
                raise TransferFailed("cancelled")
        if artifact is None:
            raise TransferFailed("incomplete_file")
        maximum = request.max_bytes + (65536 if artifact.members else 0)
        if artifact.bytes > maximum or (
            artifact.members
            and (
                len(artifact.members) < 2
                or sum(m.bytes for m in artifact.members) > request.max_bytes
            )
        ):
            raise TransferFailed("too_large")
        if artifact.source_url is not None:
            validate_url(artifact.source_url)
        for member in artifact.members:
            if member.source_url is not None:
                validate_url(member.source_url)
        renewed = None
        if artifact.cookies is not None:
            try:
                raw = base64.b64decode(artifact.cookies, validate=True)
                if len(raw) > self.config.source_session_max_cookie_bytes:
                    raise ValueError
                renewed = SecretBytes(raw)
            except ValueError:
                raise TransferFailed("source_auth_unavailable") from None
        root = self.config.artifact_root
        await disk_call(root.mkdir, 0o700, True, True)
        free = await disk_call(shutil.disk_usage, root)
        if free.free < artifact.bytes + 100_000_000:
            raise TransferFailed("storage_full")
        stem = f"{request.id}-{request.token}"
        temporary = root / f"{stem}.part"
        destination = root / f"{stem}.dat"
        checksum = root / f"{stem}.sha256"
        if await disk_call(destination.exists):
            raise TransferFailed("incomplete_file")
        output = await disk_call(temporary.open, "xb")
        digest, size = hashlib.sha256(), 0
        try:
            async for chunk in stream.iter_chunked(65536):
                size += len(chunk)
                if size > artifact.bytes:
                    raise TransferFailed("incomplete_file")
                digest.update(chunk)
                await disk_call(output.write, chunk)
            if size != artifact.bytes or digest.hexdigest() != artifact.sha256:
                raise TransferFailed("incomplete_file")
            await disk_call(output.close)
            await disk_call(temporary.replace, destination)
            await disk_call(checksum.write_text, digest.hexdigest())
            return SourceFile(
                artifact.bytes,
                artifact.filename,
                artifact.source_url,
                renewed,
                tuple(
                    SourceMember(
                        m.archive_name, m.filename, m.bytes, m.source_url
                    )
                    for m in artifact.members
                ),
                media=artifact.media,
            )
        except BaseException:
            await disk_call(output.close)
            await disk_call(temporary.unlink, True)
            await disk_call(destination.unlink, True)
            await disk_call(checksum.unlink, True)
            raise


class UnknownRemoteExtractor(RemoteExtractor):
    """Use separate credentials and IPC without changing provider routing."""

    def __init__(self, config: Runtime):
        super().__init__(
            config.model_copy(
                update={
                    "source_engine_socket": config.unknown_engine_socket,
                    "source_engine_key": config.unknown_engine_key,
                }
            )
        )
