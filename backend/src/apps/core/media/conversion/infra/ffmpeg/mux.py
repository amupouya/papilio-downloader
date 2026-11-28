from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing, asynccontextmanager, suppress
from pathlib import Path
from subprocess import DEVNULL, PIPE
from tempfile import TemporaryDirectory

from anyio import fail_after, open_file, open_process
from anyio.abc import Process

from src.shared.media.errors import MediaSourceError


class MP4TrackMuxer:
    @asynccontextmanager
    async def open(
        self,
        video: AsyncIterator[bytes],
        audio: AsyncIterator[bytes],
        *,
        max_bytes: int,
    ) -> AsyncGenerator[AsyncIterator[bytes]]:
        """Copy known MP4 streams into one bounded, fragmented MP4 stream."""
        with TemporaryDirectory(prefix="papilio-mp4-") as folder:
            video_path, audio_path = (
                Path(folder) / "video.mp4",
                Path(folder) / "audio.mp4",
            )
            size = await self._save(video, video_path, max_bytes)
            await self._save(audio, audio_path, max_bytes - size)
            try:
                process = await open_process(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-loglevel",
                        "error",
                        *self._input(video_path),
                        *self._input(audio_path),
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-map_metadata",
                        "-1",
                        "-c",
                        "copy",
                        "-f",
                        "mp4",
                        "-movflags",
                        "+frag_keyframe+empty_moov+default_base_moof",
                        "pipe:1",
                    ],
                    stdin=DEVNULL,
                    stdout=PIPE,
                    stderr=DEVNULL,
                )
            except OSError:
                raise MediaSourceError("mp4_mux_unavailable") from None
            async with process:
                try:
                    async with aclosing(
                        self._copy(process, max_bytes)
                    ) as chunks:
                        yield chunks
                finally:
                    if process.returncode is None:
                        with suppress(ProcessLookupError):
                            process.kill()

    @staticmethod
    def _input(path: Path) -> list[str]:
        # The MOV demuxer cannot interpret these inputs as playlists.
        return [
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-enable_drefs",
            "0",
            "-i",
            str(path),
        ]

    @staticmethod
    async def _save(
        source: AsyncIterator[bytes], path: Path, limit: int
    ) -> int:
        size = 0
        async with await open_file(path, "wb") as file:
            async for chunk in source:
                size += len(chunk)
                if size > limit:
                    raise MediaSourceError("file_too_large")
                await file.write(chunk)
        if size == 0:
            raise MediaSourceError("empty_track")
        return size

    @staticmethod
    async def _copy(process: Process, limit: int) -> AsyncGenerator[bytes]:
        assert process.stdout is not None
        size = 0
        try:
            with fail_after(30):
                async for chunk in process.stdout:
                    size += len(chunk)
                    if size > limit:
                        raise MediaSourceError("file_too_large")
                    yield chunk
                if await process.wait() != 0 or size == 0:
                    raise MediaSourceError("mp4_mux_failed")
        except TimeoutError:
            raise MediaSourceError("mp4_mux_timeout") from None
