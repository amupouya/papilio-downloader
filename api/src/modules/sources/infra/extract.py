import asyncio
import json
import os
import shutil
import signal
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from src.config.settings import Runtime
from src.modules.sources.domain.urls import validate_url
from src.modules.sources.infra.direct import DirectTransfer, TransferFailed


class SourceTransfer:
    def __init__(self, config: Runtime):
        self.config = config
        self.direct = DirectTransfer(config)

    async def download(
        self,
        id: str,
        token: str,
        url: str,
        progress: Callable[[int], Awaitable[bool]],
    ) -> tuple[int, str]:
        validate_url(url)
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
        if (
            host == "spotify.com"
            or host.endswith(".spotify.com")
            or host == "spotify.link"
        ):
            raise TransferFailed("spotify_unavailable")
        domains = (
            "youtube.com",
            "youtu.be",
            "instagram.com",
            "soundcloud.com",
        )
        if not any(
            host == domain or host.endswith("." + domain) for domain in domains
        ):
            return await self.direct.download(id, token, url, progress)
        stem = f"{UUID(id)}-{UUID(token)}"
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
        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "src.modules.sources.infra.extract_child",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                env=env,
                start_new_session=True,
            )
        except OSError:
            shutil.rmtree(scratch, ignore_errors=True)
            raise
        request = json.dumps(
            {
                "url": url,
                "root": str(scratch),
                "max_bytes": self.config.max_bytes,
            }
        ).encode()
        completion = asyncio.create_task(process.communicate(request))
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                while not completion.done():
                    await asyncio.wait({completion}, timeout=1)
                    size = 0
                    for part in scratch.rglob("*"):
                        try:
                            if part.is_file():
                                size += part.stat().st_size
                        except FileNotFoundError:
                            pass  # Native merging can remove a finished part.
                    if size > 2 * self.config.max_bytes:
                        raise TransferFailed("too_large")
                    if shutil.disk_usage(root).free < 100_000_000:
                        raise TransferFailed("storage_full")
                    if not await progress(min(size, self.config.max_bytes)):
                        raise TransferFailed("cancelled")
                output, _ = await completion
                if process.returncode:
                    code = (
                        "too_large"
                        if process.returncode == -signal.SIGXFSZ
                        else "transfer_failed"
                    )
                    raise TransferFailed(code)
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
        except TimeoutError:
            raise TransferFailed("transfer_failed") from None
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            if process.returncode is None:
                await process.wait()
            await completion
            shutil.rmtree(scratch, ignore_errors=True)
