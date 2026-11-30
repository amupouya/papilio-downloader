from pathlib import Path
from subprocess import DEVNULL

from anyio import fail_after, run_process
from pydantic import ValidationError

from src.apps.core.media.inspection.domain.models.inspection import (
    MediaInspection,
)
from src.apps.core.media.inspection.infra.ffprobe.mappers import (
    InspectionMapper,
)
from src.apps.core.media.inspection.infra.ffprobe.schemas import MediaFacts
from src.shared.infra.ffmpeg.inputs import MediaInputs
from src.shared.media.errors import MediaSourceError


class FFprobeInspector:
    _inspection_timeout_seconds = 12

    async def inspect(self, path: Path, filename: str) -> MediaInspection:
        """Read bounded stream facts from a staged local file.

        Args:
            path: Private local path containing the media bytes.
            filename: Logical file name identifying its container.
        Returns:
            Stream codecs, dimensions, and duration in seconds when known.
        Raises:
            MediaSourceError: The file could not be probed.
        """
        try:
            with fail_after(self._inspection_timeout_seconds):
                process = await run_process(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        *MediaInputs.arguments(path, filename),
                        "-show_entries",
                        "stream=codec_name,codec_type,width,height,bit_rate,duration"
                        ":stream_disposition=attached_pic:format=duration",
                        "-of",
                        "json",
                    ],
                    stdin=DEVNULL,
                    stderr=DEVNULL,
                    check=False,
                )
            if process.returncode != 0:
                raise MediaSourceError("download_format_inspection_failed")
            facts = MediaFacts.model_validate_json(process.stdout)
        except (OSError, TimeoutError, ValidationError):
            raise MediaSourceError(
                "download_format_inspection_failed"
            ) from None
        return InspectionMapper.result(facts)
