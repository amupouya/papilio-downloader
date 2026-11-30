from m3u8 import M3U8
from yarl import URL

from src.apps.core.media.streams.domain.errors import ManifestError
from src.apps.core.media.streams.domain.models.manifests import (
    HLSRendition,
    HLSVariant,
    Segment,
    StreamManifest,
    StreamTrack,
)
from src.shared.infra.http.network import PublicURL

from .ranges import ManifestRanges


class HLSManifestReader:
    @classmethod
    def read(cls, raw: bytes, origin: URL, urls: PublicURL) -> StreamManifest:
        """Parse a HLS master or finite unencrypted media playlist."""
        try:
            source = raw.decode("utf-8-sig")
            if source.partition("\n")[0].strip() != "#EXTM3U":
                raise ValueError
        except ValueError:
            raise ManifestError("invalid_hls") from None
        try:
            # Strict parser errors can include the original manifest line.
            playlist = M3U8(source, strict=True)
        except Exception:
            raise ManifestError("invalid_hls") from None
        try:
            if any(
                key and key.method != "NONE"
                for key in (*playlist.keys, *playlist.session_keys)
            ):
                raise ManifestError("encrypted_hls")
            if playlist.is_variant:
                result = StreamManifest(
                    variants=cls._variants(playlist, origin, urls)
                )
            else:
                track = StreamTrack(
                    id="hls", segments=cls._segments(playlist, origin, urls)
                )
                result = StreamManifest(tracks=(track,))
        except (TypeError, ValueError, KeyError):
            raise ManifestError("invalid_hls") from None
        return result

    @staticmethod
    def _variants(
        playlist: M3U8, origin: URL, urls: PublicURL
    ) -> tuple[HLSVariant, ...]:
        if not 0 < len(playlist.playlists) <= 64 or len(playlist.media) > 64:
            raise ManifestError("invalid_hls_variants")
        variants: list[HLSVariant] = []
        for variant in playlist.playlists:
            bandwidth = variant.stream_info.bandwidth
            dimensions = variant.stream_info.resolution
            if bandwidth is None or bandwidth < 1:
                raise ManifestError("invalid_hls_bandwidth")
            variants.append(
                HLSVariant(
                    url=str(urls.redirect(origin, variant.uri)),
                    bandwidth=bandwidth,
                    resolution=min(dimensions) if dimensions else None,
                    audio=tuple(
                        HLSRendition(
                            str(urls.redirect(origin, media.uri))
                            if media.uri is not None
                            else None,
                            media.name,
                            media.language,
                        )
                        for media in variant.media
                        if media.type == "AUDIO"
                    ),
                )
            )
        return tuple(variants)

    @classmethod
    def _segments(
        cls, playlist: M3U8, origin: URL, urls: PublicURL
    ) -> tuple[Segment, ...]:
        if not playlist.is_endlist:
            raise ManifestError("unfinished_hls")
        if playlist.skip:
            raise ManifestError("partial_hls_playlist")
        if playlist.is_i_frames_only or not 0 < len(playlist.segments) <= 4096:
            raise ManifestError("invalid_hls_segments")
        result: list[Segment] = []
        previous: Segment | None = None
        current_init: Segment | None = None
        for entry in playlist.segments:
            if entry.gap_tag or entry.discontinuity or not entry.uri:
                raise ManifestError("unsupported_hls_segment")
            if entry.init_section:
                if not entry.init_section.uri:
                    raise ManifestError("invalid_hls_initialization")
                init = cls._segment(
                    origin,
                    urls,
                    entry.init_section.uri,
                    entry.init_section.byterange,
                    None,
                )
                if init != current_init:
                    if current_init is not None:
                        raise ManifestError("changed_hls_initialization")
                    result.append(init)
                    current_init = init
            segment = cls._segment(
                origin, urls, entry.uri, entry.byterange, previous
            )
            result.append(segment)
            previous = segment
        return tuple(result)

    @staticmethod
    def _segment(
        origin: URL,
        urls: PublicURL,
        uri: str,
        range_text: str | None,
        previous: Segment | None,
    ) -> Segment:
        url = str(urls.redirect(origin, uri))
        if not range_text:
            result = Segment(url)
        else:
            length, delim, start = range_text.partition("@")
            if not delim:
                if (
                    previous is None
                    or previous.byte_range is None
                    or previous.url != url
                ):
                    raise ManifestError("invalid_hls_range")
                offset = previous.byte_range.start + previous.byte_range.length
            else:
                offset = int(start)
            result = Segment(url, ManifestRanges.create(offset, int(length)))
        return result
