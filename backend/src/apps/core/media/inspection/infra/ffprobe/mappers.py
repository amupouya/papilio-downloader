from src.apps.core.media.inspection.domain.models.inspection import (
    MediaInspection,
    MediaTrack,
)
from src.apps.core.media.inspection.infra.ffprobe.schemas import MediaFacts


class InspectionMapper:
    @staticmethod
    def result(facts: MediaFacts) -> MediaInspection:
        """Map probe values to codec, dimension and duration facts."""
        return MediaInspection(
            tuple(
                MediaTrack(
                    item.codec_type,
                    item.codec_name,
                    item.width,
                    item.height,
                    item.bit_rate,
                    item.duration,
                    item.disposition.attached_pic,
                )
                for item in facts.streams
            ),
            facts.container.duration,
        )
