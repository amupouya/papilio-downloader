from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from subprocess import DEVNULL
from tempfile import TemporaryDirectory

from anyio import AsyncFile, fail_after, open_file, run_process
from anyio import Path as AsyncPath
from papilio.core.config import StorageConfig

from src.apps.core.media.conversion.domain.models.conversion import (
    FormattedMedia,
)
from src.apps.core.media.conversion.domain.selection import ConversionPolicy
from src.apps.core.media.conversion.infra.ffmpeg.commands import (
    Encoding,
    FormatCommands,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.media.inspection.app.helper.files import MediaDescriptors
from src.apps.core.media.inspection.app.helper.tracks import MediaTracks
from src.apps.core.media.inspection.app.interfaces.files import IMediaInspector
from src.apps.core.media.inspection.domain.models.inspection import (
    MediaInspection,
)
from src.shared.infra.ffmpeg.inputs import MediaInputs
from src.shared.media.chunks import CheckedMediaChunks
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaBody


class FormatConversion:
    _processing_timeout_seconds = 120

    def __init__(
        self, storage: StorageConfig, inspector: IMediaInspector
    ) -> None:
        self.limit = storage.max_file_size
        self.inspector = inspector

    @asynccontextmanager
    async def open(
        self,
        filename: str,
        mime_type: str,
        body: MediaBody,
        output_format: OutputFormat,
        *,
        resolution: int | None = None,
        on_conversion: Callable[[int], Awaitable[None]] | None = None,
    ) -> AsyncGenerator[FormattedMedia]:
        """Borrow an original, remuxed or converted local file."""
        kind = MediaDescriptors.kind_for(filename, mime_type)
        if ConversionPolicy.needs_processing(
            kind, output_format, body.resolution or resolution
        ):
            async with self._processed(
                filename, mime_type, body, output_format, on_conversion
            ) as file:
                yield file
        else:
            yield FormattedMedia(filename, mime_type, body)

    @asynccontextmanager
    async def _processed(
        self,
        filename: str,
        mime_type: str,
        body: MediaBody,
        output_format: OutputFormat,
        on_conversion: Callable[[int], Awaitable[None]] | None,
    ) -> AsyncGenerator[FormattedMedia]:
        with TemporaryDirectory(prefix="papilio-format-") as folder:
            source = Path(folder) / "source"
            source_input = MediaInputs.arguments(source, filename)
            async with CheckedMediaChunks(body) as chunks:
                size = await self._write(source, chunks)
            media = await self.inspector.inspect(source, filename)
            encoding = FormatCommands.select(media, output_format)
            if encoding is not None:
                filename = f"{Path(filename).stem}.{encoding.extension}"
                mime_type = encoding.mime
                source = Path(folder) / "output"
                if on_conversion is not None:
                    await on_conversion(self._processing_timeout_seconds)
                size = await self._convert(source_input, encoding, source)
                result = await self.inspector.inspect(source, filename)
                self._verify(media, result, encoding)
            async with await open_file(source, "rb") as file:
                yield FormattedMedia(
                    filename, mime_type, MediaBody(size, self._read(file))
                )

    @staticmethod
    async def _read(file: AsyncFile[bytes]) -> AsyncGenerator[bytes]:
        while chunk := await file.read(64 * 1024):
            yield chunk

    async def _write(self, target: Path, chunks: AsyncIterator[bytes]) -> int:
        size = 0
        async with await open_file(target, "wb") as file:
            async for chunk in chunks:
                size += len(chunk)
                if size > self.limit:
                    raise MediaSourceError("file_too_large")
                await file.write(chunk)
        if not size:
            raise MediaSourceError("empty_file")
        return size

    async def _convert(
        self, source: list[str], encoding: Encoding, target: Path
    ) -> int:
        try:
            with fail_after(self._processing_timeout_seconds):
                process = await run_process(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-loglevel",
                        "error",
                        *source,
                        "-map_metadata",
                        "-1",
                        *encoding.arguments,
                        "-fs",
                        str(2 * self.limit),
                        str(target),
                    ],
                    stdin=DEVNULL,
                    stderr=DEVNULL,
                    stdout=DEVNULL,
                    check=False,
                )
            if process.returncode != 0:
                raise MediaSourceError("download_format_conversion_failed")
            size = (await AsyncPath(target).stat()).st_size
            if size > self.limit:
                raise MediaSourceError("file_too_large")
            if not size:
                raise MediaSourceError("empty_file")
        except (OSError, TimeoutError):
            raise MediaSourceError(
                "download_format_conversion_failed"
            ) from None
        return size

    @staticmethod
    def _verify(
        source: MediaInspection, output: MediaInspection, encoding: Encoding
    ) -> None:
        tracks = (
            (MediaTracks.audio(source), MediaTracks.audio(output))
            if encoding.verify_audio
            else (MediaTracks.video(source), MediaTracks.video(output))
        )
        before, after = tracks
        if (
            before is None
            or after is None
            or (
                MediaTracks.audio(source) is not None
                and MediaTracks.audio(output) is None
            )
        ):
            raise MediaSourceError("incomplete_media")
        duration = before.duration or source.duration
        actual = after.duration or output.duration
        if duration is not None and (
            actual is None
            or abs(actual - duration) > max(0.5, duration * 0.01)
        ):
            raise MediaSourceError("incomplete_media")
