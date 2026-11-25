from src.apps.core.downloader.media.domain.results.manifests import (
    HLSVariant,
    StreamTrack,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError


class MediaSelection:
    @staticmethod
    def select_hls_variant(
        variants: tuple[HLSVariant, ...], kind: MediaKind
    ) -> str:
        variant = max(variants, key=lambda item: item.bandwidth)
        if not variant.audio:
            return variant.url
        if kind is not MediaKind.AUDIO:
            raise MediaSourceError("separate_audio_requires_merge")
        return variant.audio[0].url

    @staticmethod
    def require_complete_track(tracks: tuple[StreamTrack, ...]) -> StreamTrack:
        if len(tracks) != 1:
            raise MediaSourceError("no_single_complete_media_track")
        return tracks[0]
