from src.apps.core.media.streams.domain.results.manifests import (
    HLSVariant,
    StreamTrack,
)
from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class MediaSelection:
    @classmethod
    def split_mp4(
        cls,
        asset: MediaAsset,
        tracks: tuple[StreamTrack, ...],
        *,
        max_height: int | None = None,
    ) -> tuple[StreamTrack, StreamTrack] | None:
        if (
            asset.manifest is not ManifestFormat.DASH
            or asset.kind is not MediaKind.VIDEO
            or asset.extension != "mp4"
            or {track.media_type for track in tracks}
            != {"video/mp4", "audio/mp4"}
        ):
            result = None
        else:
            videos = tuple(
                track for track in tracks if track.media_type == "video/mp4"
            )
            result = (
                cls.select_complete_track(
                    videos, MediaKind.VIDEO, max_height=max_height
                ),
                cls.select_complete_track(tracks, MediaKind.AUDIO),
            )
        return result

    @classmethod
    def complete_track(
        cls,
        asset: MediaAsset,
        tracks: tuple[StreamTrack, ...],
        *,
        max_height: int | None = None,
    ) -> StreamTrack:
        if (
            asset.manifest is ManifestFormat.DASH
            and asset.kind is MediaKind.AUDIO
            and asset.extension in {"m4a", "mp4"}
        ):
            tracks = tuple(
                track for track in tracks if track.media_type == "audio/mp4"
            )
            kind = MediaKind.AUDIO
        elif (
            asset.manifest is ManifestFormat.DASH
            and asset.kind is MediaKind.VIDEO
            and tracks
            and all(
                track.media_type in {"audio/mp4", "audio/webm"}
                for track in tracks
            )
        ):
            mime = (
                "audio/mp4"
                if any(track.media_type == "audio/mp4" for track in tracks)
                else "audio/webm"
            )
            tracks = tuple(
                track for track in tracks if track.media_type == mime
            )
            kind = MediaKind.AUDIO
        else:
            kind = asset.kind
        return cls.select_complete_track(tracks, kind, max_height=max_height)

    @staticmethod
    def select_hls_variant(
        variants: tuple[HLSVariant, ...],
        kind: MediaKind,
        *,
        max_height: int | None = None,
    ) -> tuple[str, int | None]:
        variant = max(variants, key=lambda item: item.bandwidth)
        if max_height is not None and kind is MediaKind.VIDEO:
            fits = [
                item
                for item in variants
                if item.resolution and item.resolution <= max_height
            ]
            if fits:
                variant = max(
                    fits,
                    key=lambda item: (item.resolution or 0, item.bandwidth),
                )
        if kind is MediaKind.AUDIO:
            result = next(
                (item.url for item in variant.audio if item.url is not None),
                variant.url,
            )
        else:
            if variant.audio and all(
                item.url is not None for item in variant.audio
            ):
                raise MediaSourceError("separate_audio_requires_merge")
            result = variant.url
        return result, variant.resolution if kind is MediaKind.VIDEO else None

    @staticmethod
    def select_complete_track(
        tracks: tuple[StreamTrack, ...],
        kind: MediaKind,
        *,
        max_height: int | None = None,
    ) -> StreamTrack:
        if len(tracks) == 1 and tracks[0].media_type is None:
            result = tracks[0]

        else:
            prefix = f"{kind.value}/"
            candidates = tuple(
                track
                for track in tracks
                if track.media_type and track.media_type.startswith(prefix)
            )
            if not candidates or (
                kind is not MediaKind.AUDIO and len(candidates) != len(tracks)
            ):
                raise MediaSourceError("no_single_complete_media_track")
            if len(candidates) == 1:
                result = candidates[0]

            else:
                group = candidates[0].adaptation_set
                if group is None or any(
                    track.adaptation_set != group for track in candidates
                ):
                    raise MediaSourceError("no_single_complete_media_track")
                result = max(
                    candidates, key=lambda track: track.bandwidth or 0
                )
                if max_height is not None and kind is MediaKind.VIDEO:
                    fits = [
                        track
                        for track in candidates
                        if track.resolution and track.resolution <= max_height
                    ]
                    if fits:
                        result = max(
                            fits,
                            key=lambda track: (
                                track.resolution or 0,
                                track.bandwidth or 0,
                            ),
                        )
        return result
