import asyncio
import json
import os
import signal
import sys
from pathlib import Path

from downloader_contracts.music import MusicTrack


class RecognitionProcess:
    def __init__(
        self,
        heavy_slots: asyncio.Semaphore,
        process_seconds: int = 30,
        sample_seconds: int = 12,
    ):
        self.slots = heavy_slots
        self.seconds, self.sample_seconds = process_seconds, sample_seconds

    async def recognize(self, path: Path, checksum: Path) -> MusicTrack | None:
        async with self.slots:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "src.modules.recognition.infra.child",
                str(path),
                str(checksum),
                str(self.sample_seconds),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True,
                env={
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
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
            )
            try:
                async with asyncio.timeout(self.seconds):
                    output, _ = await process.communicate()
                if process.returncode or len(output) > 16384:
                    raise ValueError("recognition_unavailable")
                result = json.loads(output)
                if result.get("error"):
                    raise ValueError("recognition_unavailable")
                return (
                    MusicTrack.model_validate(result["track"])
                    if result.get("track")
                    else None
                )
            finally:
                if process.returncode is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                await process.wait()
