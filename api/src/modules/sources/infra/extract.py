import asyncio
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

from downloader_contracts.api import TransferProgress
from src.config.settings import Runtime
from src.modules.sources.domain.errors import TransferFailed
from src.modules.sources.domain.urls import validate_url


class ExtractorProcess:
    def __init__(self, config: Runtime):
        self.config = config

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[TransferProgress], Awaitable[bool]],
    ) -> tuple[int, str]:
        validate_url(url)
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
            asyncio.to_thread(self._extract, stem, url, stop, checkpoint)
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
    ) -> tuple[int, str]:
        root = self.config.artifact_root
        root.mkdir(parents=True, exist_ok=True)
        if (
            shutil.disk_usage(root).free
            < 2 * self.config.max_bytes + 100_000_000
        ):
            raise TransferFailed("storage_full")
        scratch = root / (stem + ".work")
        scratch.mkdir()
        env = {
            key: os.environ[key]
            for key in ("PATH", "PYTHONPATH", "SSL_CERT_FILE")
            if key in os.environ
        }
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
                "root": str(scratch),
                "max_bytes": self.config.max_bytes,
            }
        ).encode()
        try:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "src.modules.sources.infra.extract_child",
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
                if size > 2 * self.config.max_bytes:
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
            return result["bytes"], result["filename"]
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
