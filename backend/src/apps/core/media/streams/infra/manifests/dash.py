from xml.etree.ElementTree import Element, ParseError

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring
from yarl import URL

from src.apps.core.media.streams.domain.errors import ManifestError
from src.apps.core.media.streams.domain.models.manifests import (
    Segment,
    StreamManifest,
    StreamTrack,
)
from src.apps.core.media.streams.infra.manifests.dash_templates import (
    MAX_TRACK_SEGMENTS,
    DASHTemplate,
)
from src.shared.infra.http.network import PublicURL

from .ranges import ManifestRanges


class DASHManifestReader:
    def __init__(self, urls: PublicURL) -> None:
        self.urls = urls

    def read(self, raw: bytes, origin: URL) -> StreamManifest:
        """Read ordered unencrypted tracks from a finite DASH manifest."""
        try:
            root = fromstring(raw, forbid_dtd=True)
            if root.tag.rsplit("}", 1)[-1] != "MPD":
                raise ManifestError("expected_dash")
            periods = root.findall("{*}Period")
            if root.get("type", "static") != "static" or len(periods) != 1:
                raise ManifestError("unsupported_dash_periods")
            if root.find(".//{*}ContentProtection") is not None:
                raise ManifestError("protected_dash")
            period = periods[0]
            origin = self._base(self._base(origin, root), period)
            duration = period.get("duration") or root.get(
                "mediaPresentationDuration"
            )
            tracks = self._tracks(period, origin, duration)
        except (ParseError, DefusedXmlException, ValueError, ArithmeticError):
            raise ManifestError("invalid_dash") from None
        return StreamManifest(tracks=tuple(tracks))

    def _tracks(
        self, period: Element, origin: URL, duration: str | None
    ) -> list[StreamTrack]:
        tracks: list[StreamTrack] = []
        segment_count = 0
        for index, group in enumerate(period.findall("{*}AdaptationSet")):
            if group.get("contentType") == "text" or (
                group.get("mimeType") or ""
            ).startswith("text/"):
                continue
            group_origin = self._base(origin, group)
            for representation in group.findall("{*}Representation"):
                base = self._base(group_origin, representation)
                segments = self._segments(
                    base, group, representation, duration
                )
                segment_count += len(segments)
                if len(tracks) == 64 or segment_count > 16384:
                    raise ManifestError("too_many_dash_segments")
                bandwidth = representation.get("bandwidth")
                width = representation.get("width") or group.get("width")
                height = representation.get("height") or group.get("height")
                tracks.append(
                    StreamTrack(
                        id=representation.get("id") or str(len(tracks) + 1),
                        segments=segments,
                        media_type=representation.get("mimeType")
                        or group.get("mimeType"),
                        bandwidth=int(bandwidth) if bandwidth else None,
                        resolution=(
                            min(int(width), int(height))
                            if width and height
                            else None
                        ),
                        adaptation_set=index,
                    )
                )
        if not tracks:
            raise ManifestError("no_dash_tracks")
        return tracks

    def _segments(
        self,
        base: URL,
        group: Element,
        representation: Element,
        duration: str | None,
    ) -> tuple[Segment, ...]:
        segment_list = self._inherited(representation, group, "SegmentList")
        if segment_list is not None:
            result = self._list(base, segment_list)
        elif (
            template := self._inherited(
                representation, group, "SegmentTemplate"
            )
        ) is not None:
            result = self._template(base, template, representation, duration)
        elif (
            index := self._inherited(representation, group, "SegmentBase")
        ) is not None:
            result = self._indexed_file(base, representation, index)
        else:
            raise ManifestError("unsupported_dash_segments")
        return result

    @staticmethod
    def _inherited(
        representation: Element, group: Element, tag: str
    ) -> Element | None:
        path = "{*}" + tag
        node = representation.find(path)
        if node is None:
            node = group.find(path)
        return node

    def _template(
        self,
        base: URL,
        template: Element,
        representation: Element,
        duration: str | None,
    ) -> tuple[Segment, ...]:
        if not (media := template.get("media")):
            raise ManifestError("unsupported_dash_segments")
        parser = DASHTemplate(template, representation)
        points = parser.points(duration)
        segments: list[Segment] = []
        if initialization := template.get("initialization"):
            number, time = points[0]
            segments.append(
                self._segment(
                    base, parser.expand(initialization, number, time)
                )
            )
        segments.extend(
            self._segment(base, parser.expand(media, number, time))
            for number, time in points
        )
        return tuple(segments)

    @staticmethod
    def _indexed_file(
        base: URL, representation: Element, index: Element
    ) -> tuple[Segment, ...]:
        if (
            not representation.findtext("{*}BaseURL", "").strip()
            or base.path.endswith("/")
            or any(node.get("sourceURL") for node in index)
        ):
            raise ManifestError("unsupported_dash_segment_base")
        # All indexed fragments already belong to the initializable file.
        return (Segment(str(base)),)

    def _base(self, base: URL, node: Element) -> URL:
        relative = node.findtext("{*}BaseURL", "").strip()
        return self.urls.redirect(base, relative) if relative else base

    def _list(self, base: URL, node: Element) -> tuple[Segment, ...]:
        entries = node.findall("{*}SegmentURL")
        if not 0 < len(entries) <= MAX_TRACK_SEGMENTS:
            raise ManifestError("invalid_dash_segment_count")
        segments: list[Segment] = []
        init = node.find("{*}Initialization")
        if init is not None:
            segments.append(
                self._segment(base, init.get("sourceURL"), init.get("range"))
            )
        segments.extend(
            self._segment(base, entry.get("media"), entry.get("mediaRange"))
            for entry in entries
        )
        return tuple(segments)

    def _segment(
        self, base: URL, url: str | None, byte_range: str | None = None
    ) -> Segment:
        if not url and not byte_range:
            raise ManifestError("missing_dash_segment")
        destination = self.urls.redirect(base, url) if url else base
        if byte_range:
            start, end = map(int, byte_range.split("-"))
            result = Segment(
                str(destination), ManifestRanges.create(start, end - start + 1)
            )
        else:
            result = Segment(str(destination))
        return result
