from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.media import MediaKind


class ConversionPolicy:
    @staticmethod
    def needs_processing(
        kind: MediaKind | None, output: OutputFormat, resolution: int | None
    ) -> bool:
        """Keep originals and compatible renditions on the live stream."""
        if kind is MediaKind.VIDEO:
            cap = output.height
            result = output.audio_only or (
                cap is not None and (resolution is None or resolution > cap)
            )
        else:
            result = kind is MediaKind.AUDIO and output.bitrate is not None
        return result
