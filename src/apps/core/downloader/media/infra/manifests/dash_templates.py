import re
from decimal import Decimal
from math import ceil
from xml.etree.ElementTree import Element

from src.apps.core.downloader.media.domain.errors import ManifestError

_DURATION = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?")
MAX_TRACK_SEGMENTS = 4096


class DASHTemplate:
    def __init__(self, element: Element, representation: Element) -> None:
        self.element = element
        self.identity = representation.get("id")
        bandwidth = representation.get("bandwidth")
        self.bandwidth = int(bandwidth) if bandwidth else None

    def expand(self, template: str, number: int, time: int) -> str:
        """Expand DASH substitutions for one point in the media timeline."""
        values = {
            "RepresentationID": self.identity,
            "Bandwidth": self.bandwidth,
            "Number": number,
            "Time": time,
        }
        pieces = template.split("$")
        if len(pieces) % 2 == 0:
            raise ManifestError("invalid_dash_template")
        for index in range(1, len(pieces), 2):
            name, _, spec = pieces[index].partition("%")
            if not name:
                pieces[index] = "$"
                continue
            value = values.get(name)
            if value is None or (
                spec
                and (
                    type(value) is not int
                    or not re.fullmatch(r"0[1-9]d", spec)
                )
            ):
                raise ManifestError("invalid_dash_template")
            pieces[index] = format(value, spec)
        return "".join(pieces)

    def points(self, period_duration: str | None) -> list[tuple[int, int]]:
        """Return bounded segment numbers and timestamps in playback order."""
        start = int(self.element.get("startNumber", "1"))
        timeline = self.element.find("{*}SegmentTimeline")
        if timeline is not None:
            times = self._timeline(timeline, period_duration)
        else:
            duration = int(self.element.get("duration", "0"))
            if duration <= 0:
                raise ManifestError("unsupported_dash_template")
            count = ceil(Decimal(self._ticks(period_duration)) / duration)
            self._bound(count)
            times = range(0, count * duration, duration)
        return list(zip(range(start, start + len(times)), times, strict=True))

    def _timeline(
        self, timeline: Element, period_duration: str | None
    ) -> list[int]:
        entries = timeline.findall("{*}S")
        times: list[int] = []
        position = 0
        for index, entry in enumerate(entries):
            start = int(entry.get("t", str(position)))
            duration = int(entry.get("d", "0"))
            repeat = int(entry.get("r", "0"))
            if start < position or duration <= 0 or repeat < -1:
                raise ManifestError("invalid_dash_timeline")
            if repeat == -1:
                if index + 1 < len(entries):
                    boundary = int(entries[index + 1].get("t", "0"))
                else:
                    offset = int(
                        self.element.get("presentationTimeOffset", "0")
                    )
                    boundary = offset + self._ticks(period_duration)
                count = ceil(Decimal(boundary - start) / duration)
            else:
                count = repeat + 1
            self._bound(count, len(times))
            position = start + count * duration
            times.extend(range(start, position, duration))
        self._bound(len(times))
        return times

    def _ticks(self, value: str | None) -> int:
        match = _DURATION.fullmatch(value or "")
        scale = int(self.element.get("timescale", "1"))
        if match is None or scale <= 0:
            raise ManifestError("unbounded_dash_template")
        hours, minutes, seconds = (
            Decimal(part or 0) for part in match.groups()
        )
        return ceil((hours * 3600 + minutes * 60 + seconds) * scale)

    @staticmethod
    def _bound(count: int, previous: int = 0) -> None:
        if count <= 0 or count + previous > MAX_TRACK_SEGMENTS:
            raise ManifestError("invalid_dash_segment_count")
