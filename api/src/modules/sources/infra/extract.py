import asyncio
import base64
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Awaitable, Callable
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from uuid import UUID

from pydantic import SecretBytes

from downloader_contracts.api import TransferProgress
from downloader_contracts.media import MediaMetadata
from downloader_contracts.quality import DownloadProfile
from src.config.settings import Runtime
from src.modules.sources.domain.artifacts import SourceFile, SourceMember
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.platforms import source_platform
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.infra.failures import log_source_diagnostic


class ExtractorProcess:
    child_module = "src.modules.sources.infra.extract_child"

    def __init__(self, config: Runtime):
        self.config = config
        self._js_slots = asyncio.Semaphore(config.source_js_concurrency)
        self._tiktok_slot = asyncio.Semaphore(1)
        self._tiktok_next_start = 0.0

    @property
    def heavy_slots(self) -> asyncio.Semaphore:
        return self._js_slots

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
        cookies: SecretBytes | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        validate_url(url)
        platform = source_platform(url)
        if platform in {None, "youtube", "spotify"}:
            async with self._js_slots:
                if platform == "spotify":
                    file = await self._retry(
                        id,
                        token,
                        url,
                        progress,
                        cookies,
                        profile=profile,
                        attempts=self.config.spotify_transfer_attempts,
                        delay=self.config.spotify_retry_seconds,
                    )
                    return file
                return await self._run(
                    id,
                    token,
                    url,
                    progress,
                    cookies=cookies,
                    **(
                        {"profile": profile}
                        if profile != DownloadProfile.AUTO
                        else {}
                    ),
                )
        if platform == "tiktok" and self.config.tiktok_resolver_url:
            async with self._tiktok_slot:
                delay = self._tiktok_next_start - time.monotonic()
                if delay > 0:
                    await asyncio.sleep(delay)
                self._tiktok_next_start = (
                    time.monotonic()
                    + self.config.tiktok_resolver_interval_seconds
                )
                result = await self._run(
                    id, token, url, progress, profile=profile
                )
                return result
        if platform == "instagram":
            return await self._retry(
                id,
                token,
                url,
                progress,
                cookies,
                profile=profile,
                attempts=self.config.instagram_transfer_attempts,
                delay=self.config.instagram_retry_seconds,
            )
        return await self._run(
            id,
            token,
            url,
            progress,
            cookies=cookies,
            **(
                {"profile": profile} if profile != DownloadProfile.AUTO else {}
            ),
        )

    async def _retry(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
        cookies: SecretBytes | None,
        *,
        attempts: int,
        delay: float,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        # Source-only retries occur before any delivery intent. The caller's
        # transfer deadline covers all tries. Spotify retains its heavy slot.
        for attempt in range(attempts):
            try:
                file = await self._run(
                    id,
                    token,
                    url,
                    progress,
                    cookies=cookies,
                    **(
                        {"profile": profile}
                        if profile != DownloadProfile.AUTO
                        else {}
                    ),
                )
                return file
            except TransferFailed as error:
                if (
                    str(error) not in {"source_unavailable", "transfer_failed"}
                    or attempt + 1 == attempts
                ):
                    raise
                await asyncio.sleep(delay * (attempt + 1))
        raise TransferFailed("transfer_failed")

    async def normalize(
        self,
        id: str,
        token: str,
        file: SourceFile,
        progress: Callable[[TransferProgress], Awaitable[bool]],
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        result = await self._run(
            id, token, "", progress, file.filename, profile=profile
        )
        return result

    async def _run(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
        filename: str | None = None,
        cookies: SecretBytes | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        stem = f"{UUID(id)}-{UUID(token)}"
        stop = threading.Event()
        loop = asyncio.get_running_loop()

        async def notify(snapshot: TransferProgress) -> bool:
            continuing = await progress(snapshot)
            return continuing

        def checkpoint(snapshot: TransferProgress, deadline: float) -> bool:
            future = asyncio.run_coroutine_threadsafe(notify(snapshot), loop)
            try:
                while True:
                    if stop.is_set() or time.monotonic() >= deadline:
                        raise TransferFailed(
                            "cancelled" if stop.is_set() else "transfer_failed"
                        )
                    try:
                        return future.result(timeout=0.25)
                    except FutureTimeout:
                        if future.done():
                            raise
                        continue
            finally:
                if not future.done():
                    future.cancel()

        pending = asyncio.create_task(
            asyncio.to_thread(
                self._extract,
                stem,
                url,
                stop,
                checkpoint,
                filename,
                cookies,
                profile,
            )
        )
        try:
            result = await asyncio.shield(pending)
            return result
        except asyncio.CancelledError:
            stop.set()
            try:
                await pending
            except Exception:
                pass
            raise

    def _extract(
        self,
        stem: str,
        url: str,
        stop: threading.Event,
        checkpoint: Callable[[TransferProgress, float], bool],
        filename: str | None = None,
        cookies: SecretBytes | None = None,
        profile: DownloadProfile = DownloadProfile.AUTO,
    ) -> SourceFile:
        root = self.config.artifact_root
        root.mkdir(parents=True, exist_ok=True)
        if (
            shutil.disk_usage(root).free
            < 2 * self.config.max_bytes + 100_000_000
        ):
            raise TransferFailed("storage_full")
        scratch = root / (stem + ".work")
        scratch.mkdir(mode=0o700)
        env = {
            key: os.environ[key]
            for key in ("PATH", "PYTHONPATH", "SSL_CERT_FILE")
            if key in os.environ
        }
        api_root = Path(__file__).parents[4]
        contract_root = api_root.parent / "packages" / "contracts"
        env["PYTHONPATH"] = os.pathsep.join(
            dict.fromkeys(
                (
                    str(api_root),
                    str(contract_root),
                    *env.get("PYTHONPATH", "").split(os.pathsep),
                )
            )
        )
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PATH"] = (
            str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
        )
        process = None
        output: bytes | None = None
        deadline = time.monotonic() + self.config.transfer_seconds
        request = json.dumps(
            {
                "url": url,
                "profile": DownloadProfile(profile).value,
                "root": str(scratch),
                "artifact_attempt": stem,
                "max_bytes": self.config.max_bytes,
                "fragment_concurrency": (
                    self.config.source_fragment_concurrency
                ),
                "js_jitless": self.config.source_js_jitless,
                "tiktok_resolver_url": self.config.tiktok_resolver_url,
                "spotify_primary_source": self.config.spotify_primary_source,
                "spotify_youtube_fallback": (
                    self.config.spotify_youtube_fallback
                ),
                "normalize_file": str(root / (stem + ".dat"))
                if filename is not None
                else None,
                "filename": filename,
                "cookie_data": base64.b64encode(
                    cookies.get_secret_value()
                ).decode()
                if cookies is not None
                else None,
            }
        ).encode()
        try:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    self.child_module,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
                start_new_session=True,
            )
            while True:
                if stop.is_set():
                    raise TransferFailed("cancelled")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TransferFailed("transfer_failed")
                try:
                    output, _ = process.communicate(
                        request, timeout=min(1, remaining)
                    )
                    finished = True
                except subprocess.TimeoutExpired:
                    finished = False
                request = None
                size = scratch_size(scratch)
                if (
                    size
                    > 2 * self.config.max_bytes
                    + 5 * self.config.source_session_max_cookie_bytes
                ):
                    raise TransferFailed("too_large")
                if shutil.disk_usage(root).free < 100_000_000:
                    raise TransferFailed("storage_full")
                progress_file = scratch / "progress.json"
                snapshot = (
                    TransferProgress.model_validate_json(
                        progress_file.read_bytes()
                    )
                    if progress_file.is_file()
                    else TransferProgress(
                        bytes=min(size, self.config.max_bytes)
                    )
                )
                if not checkpoint(snapshot, deadline):
                    raise TransferFailed("cancelled")
                if finished:
                    break
            if process.returncode:
                code = (
                    "too_large"
                    if process.returncode == -signal.SIGXFSZ
                    else "transfer_failed"
                )
                raise TransferFailed(code)
            if output is None:
                raise TransferFailed("incomplete_file")
            result = json.loads(output)
            if result.get("error"):
                log_source_diagnostic(
                    stem[:36], "extractor", result.get("diagnostic")
                )
                raise TransferFailed(result["error"])
            file = scratch / result["file"]
            if (
                file.parent != scratch
                or file.is_symlink()
                or file.stat().st_size != result["bytes"]
            ):
                raise TransferFailed("incomplete_file")
            file.rename(root / (stem + ".dat"))
            (root / (stem + ".sha256")).write_text(result["sha256"])
            return SourceFile(
                result["bytes"],
                result["filename"],
                result.get("source_url"),
                SecretBytes((scratch / "youtube.cookies.txt").read_bytes())
                if cookies is not None
                and (scratch / "youtube.cookies.txt").is_file()
                else None,
                tuple(
                    SourceMember(
                        **{
                            **member,
                            "media": MediaMetadata.model_validate(
                                member["media"]
                            )
                            if member.get("media")
                            else None,
                        }
                    )
                    for member in result.get("members", [])
                ),
                MediaMetadata.model_validate(result["media"])
                if result.get("media")
                else None,
            )
        finally:
            try:
                if process is not None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.communicate(timeout=5)
            finally:
                shutil.rmtree(scratch, ignore_errors=True)


def scratch_size(root: Path) -> int:
    size = 0
    for part in root.rglob("*"):
        try:
            if part.is_file():
                size += part.stat().st_size
        except FileNotFoundError:
            pass
    return size
