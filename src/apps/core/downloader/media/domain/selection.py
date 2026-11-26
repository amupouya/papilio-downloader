from src.apps.core.downloader.media.domain.results.manifests import (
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
        cls, asset: MediaAsset, tracks: tuple[StreamTrack, ...]
    ) -> tuple[StreamTrack, StreamTrack] | None:
        if (
            asset.manifest is not ManifestFormat.DASH
            or asset.kind is not MediaKind.VIDEO
            or asset.extension != "mp4"
            or {track.media_type for track in tracks}
            != {"video/mp4", "audio/mp4"}
        ):
            return None
        videos = tuple(
            track for track in tracks if track.media_type == "video/mp4"
        )
        return (
            cls.select_complete_track(videos, MediaKind.VIDEO),
            cls.select_complete_track(tracks, MediaKind.AUDIO),
        )

    @classmethod
    def complete_track(
        cls, asset: MediaAsset, tracks: tuple[StreamTrack, ...]
    ) -> StreamTrack:
        if (
            asset.manifest is ManifestFormat.DASH
            and asset.kind is MediaKind.AUDIO
            and asset.extension in {"m4a", "mp4"}
        ):
            tracks = tuple(
                track for track in tracks if track.media_type == "audio/mp4"
            )
        return cls.select_complete_track(tracks, asset.kind)

    @staticmethod
    def select_hls_variant(
        variants: tuple[HLSVariant, ...], kind: MediaKind
    ) -> str:
        variant = max(variants, key=lambda item: item.bandwidth)
        if kind is MediaKind.AUDIO:
            return next(
                (item.url for item in variant.audio if item.url is not None),
                variant.url,
            )
        if variant.audio and all(
            item.url is not None for item in variant.audio
        ):
            raise MediaSourceError("separate_audio_requires_merge")
        return variant.url

    @staticmethod
    def select_complete_track(
        tracks: tuple[StreamTrack, ...], kind: MediaKind
    ) -> StreamTrack:
        if len(tracks) == 1 and tracks[0].media_type is None:
            return tracks[0]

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
            return candidates[0]

        group = candidates[0].adaptation_set
        if group is None or any(
            track.adaptation_set != group for track in candidates
        ):
            raise MediaSourceError("no_single_complete_media_track")
        return max(candidates, key=lambda track: track.bandwidth or 0)
